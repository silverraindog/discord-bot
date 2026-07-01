import os
import asyncio
import aiosqlite
from datetime import datetime, timezone, timedelta
from dateutil import parser as dateparser
import discord
from discord import app_commands

# ===== CONFIG =====
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN") or "PASTE_YOUR_DISCORD_BOT_TOKEN_HERE"
DATABASE = "tasks.db"
REMINDER_CHECK_INTERVAL = 60  # seconds
REMINDER_MINUTES_BEFORE = 10  # minutes before due

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)

# ===== DATABASE =====
async def init_db():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                creator_id INTEGER NOT NULL,
                assignee_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                due_iso TEXT NOT NULL,
                priority INTEGER NOT NULL,
                reminded INTEGER DEFAULT 0,
                completed INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        await db.commit()

async def add_task(guild_id, creator_id, assignee_id, title, due_dt, priority):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""
            INSERT INTO tasks (guild_id, creator_id, assignee_id, title, due_iso, priority, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (guild_id, creator_id, assignee_id, title, due_dt.isoformat(), priority, datetime.now(timezone.utc).isoformat()))
        await db.commit()

async def delete_task(guild_id, task_id):
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute("DELETE FROM tasks WHERE id = ? AND guild_id = ?", (task_id, guild_id))
        await db.commit()
        return cur.rowcount > 0

async def complete_task(guild_id, task_id):
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute("UPDATE tasks SET completed = 1 WHERE id = ? AND guild_id = ?", (task_id, guild_id))
        await db.commit()
        return cur.rowcount > 0

async def get_tasks(guild_id, completed=False):
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute("SELECT id, assignee_id, title, due_iso, priority FROM tasks WHERE guild_id = ? AND completed = ?", (guild_id, int(completed)))
        return await cur.fetchall()

async def get_tasks_for_user(user_id, completed=False):
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute("SELECT id, title, due_iso, priority FROM tasks WHERE assignee_id = ? AND completed = ?", (user_id, int(completed)))
        return await cur.fetchall()

async def mark_reminded(task_id):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("UPDATE tasks SET reminded = 1 WHERE id = ?", (task_id,))
        await db.commit()

# ===== REMINDER LOOP =====
async def reminder_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        now = datetime.now(timezone.utc)
        async with aiosqlite.connect(DATABASE) as db:
            cur = await db.execute("SELECT id, assignee_id, title, due_iso, priority, reminded FROM tasks WHERE reminded = 0 AND completed = 0")
            rows = await cur.fetchall()

        for tid, uid, title, due_iso, priority, reminded in rows:
            due_dt = dateparser.isoparse(due_iso)
            if now >= due_dt - timedelta(minutes=REMINDER_MINUTES_BEFORE):
                user = await bot.fetch_user(uid)
                if user:
                    try:
                        await user.send(
                            f"⏰ **Reminder:** Task #{tid} — **{title}** (Priority {priority}) "
                            f"is due soon at {due_dt.astimezone().strftime('%Y-%m-%d %H:%M')}!"
                        )
                        await mark_reminded(tid)
                    except discord.Forbidden:
                        print(f"⚠️ Could not DM user {uid}")
        await asyncio.sleep(REMINDER_CHECK_INTERVAL)

# ===== COMMAND GROUP /revolt-bot =====
revolt_group = app_commands.Group(name="revolt-bot", description="Task management commands")

@revolt_group.command(name="addtask", description="Create a new task with due date, priority, and assignee.")
@app_commands.describe(
    title="Task title",
    due="Due date/time (e.g. 2025-10-25 18:00)",
    priority="Priority 1 (high) - 5 (low)",
    assignee="User to assign the task to"
)
async def addtask(interaction: discord.Interaction, title: str, due: str, priority: int, assignee: discord.Member):
    await interaction.response.defer(ephemeral=True)
    try:
        due_dt = dateparser.parse(due)
        if due_dt.tzinfo is None:
            due_dt = due_dt.replace(tzinfo=timezone.utc)
    except Exception as e:
        await interaction.followup.send(f"❌ Invalid date format: {e}")
        return

    priority = max(1, min(5, priority))
    await add_task(interaction.guild_id, interaction.user.id, assignee.id, title, due_dt, priority)
    await interaction.followup.send(
        f"💠 Task **{title}** assigned to {assignee.mention}, due {due_dt.strftime('%Y-%m-%d %H:%M')} (Priority {priority})."
    )

@revolt_group.command(name="deletetask", description="Delete a task by ID.")
async def deletetask(interaction: discord.Interaction, task_id: int):
    await interaction.response.defer(ephemeral=True)
    ok = await delete_task(interaction.guild_id, task_id)
    await interaction.followup.send("🗑️ Task deleted." if ok else "❌ Task not found.")

@revolt_group.command(name="completetask", description="Mark a task as completed by title.")
@app_commands.describe(title="Exact or partial title of the task to mark as completed.")
async def completetask(interaction: discord.Interaction, title: str):
    await interaction.response.defer(ephemeral=True)

    async with aiosqlite.connect(DATABASE) as db:
        # find all matches for that title in the current guild
        cur = await db.execute(
            "SELECT id, title, completed FROM tasks WHERE guild_id = ? AND LOWER(title) LIKE ?",
            (interaction.guild_id, f"%{title.lower()}%")
        )
        matches = await cur.fetchall()

    if not matches:
        await interaction.followup.send(f"❌ No tasks found with title containing '{title}'.")
        return

    # If multiple matches, list them
    if len(matches) > 1:
        titles = [f"#{tid} — {t}" for tid, t, _ in matches]
        await interaction.followup.send(
            "⚠️ Multiple tasks match that name:\n" + "\n".join(titles) +
            "\nPlease be more specific or include more of the task title."
        )
        return

    task_id, task_title, completed = matches[0]
    if completed:
        await interaction.followup.send(f"✅ Task **{task_title}** is already marked as completed.")
        return

    # Mark the task as completed
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))
        await db.commit()

    await interaction.followup.send(f"✅ Task **{task_title}** marked as completed!")

@revolt_group.command(name="listtasks", description="List all active tasks in this server.")
@app_commands.describe(sort_by="Sort by 'due' or 'priority'")
async def listtasks(interaction: discord.Interaction, sort_by: str = "due"):
    await interaction.response.defer()
    rows = await get_tasks(interaction.guild_id, completed=False)
    if not rows:
        await interaction.followup.send("📭 No active tasks found in this server.")
        return

    tasks = []
    for tid, assignee_id, title, due_iso, priority in rows:
        due_dt = dateparser.isoparse(due_iso)
        tasks.append((tid, title, due_dt, priority, assignee_id))

    if sort_by == "priority":
        tasks.sort(key=lambda x: x[3])
    else:
        tasks.sort(key=lambda x: x[2])

    lines = [
        f"#{tid} — **{title}** (Priority {priority}) → <@{assignee_id}> due {due.strftime('%Y-%m-%d %H:%M')}"
        for tid, title, due, priority, assignee_id in tasks
    ]
    await interaction.followup.send("\n".join(lines))

@revolt_group.command(name="mytasks", description="List your assigned active tasks.")
@app_commands.describe(sort_by="Sort by 'due' or 'priority'")
async def mytasks(interaction: discord.Interaction, sort_by: str = "due"):
    await interaction.response.defer(ephemeral=True)
    rows = await get_tasks_for_user(interaction.user.id, completed=False)
    if not rows:
        await interaction.followup.send("📭 You have no active tasks.")
        return

    tasks = []
    for tid, title, due_iso, priority in rows:
        due_dt = dateparser.isoparse(due_iso)
        tasks.append((tid, title, due_dt, priority))

    if sort_by == "priority":
        tasks.sort(key=lambda x: x[3])
    else:
        tasks.sort(key=lambda x: x[2])

    lines = [
        f"#{tid} — **{title}** (Priority {priority}) due {due.strftime('%Y-%m-%d %H:%M')}"
        for tid, title, due, priority in tasks
    ]
    await interaction.followup.send("\n".join(lines))

@revolt_group.command(name="completedtasks", description="Show all completed tasks.")
async def completedtasks(interaction: discord.Interaction):
    await interaction.response.defer()
    rows = await get_tasks(interaction.guild_id, completed=True)
    if not rows:
        await interaction.followup.send("📭 No completed tasks found.")
        return

    lines = [
        f"✅ **{title}** (Priority {priority}) — completed by <@{assignee_id}> (was due {dateparser.isoparse(due_iso).strftime('%Y-%m-%d %H:%M')})"
        for tid, assignee_id, title, due_iso, priority in rows
    ]
    await interaction.followup.send("\n".join(lines))

# ===== BOT EVENTS =====
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    await init_db()
    tree.add_command(revolt_group)
    await tree.sync()
    bot.loop.create_task(reminder_loop())
    print("🔔 /revolt-bot commands ready and reminder loop running.")

# ===== RUN =====
bot.run(DISCORD_TOKEN)