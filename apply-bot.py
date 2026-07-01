import discord
from discord.ext import commands
from discord import app_commands, Interaction, ui

GUILD_ID = 1266385936711811183
volunteer_channel_id = 1413727428257251338  # Replace with your actual volunteer channel ID

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# === Modal for Volunteer Application ===
class VolunteerApplicationModal(ui.Modal, title="📝 Volunteer Application"):
    email = ui.TextInput(label="Email", placeholder="Enter your email", required=True)
    age = ui.TextInput(label="Age", placeholder="Enter your age", required=True, max_length=3)
    timezone = ui.TextInput(label="Timezone", placeholder="UTC-6, UTC+2, etc.", required=True)
    positions = ui.TextInput(
        label="Positions (comma-separated)",
        placeholder="DJ, Voice Actor, DJ Trainer, Ad Sales Manager, Audio Editor, etc.",
        required=True
    )
    volunteer_agree = ui.TextInput(
        label="Agree to volunteer work?",
        placeholder="Yes",
        required=True,
        default="Yes",
        max_length=3
    )

    async def on_submit(self, interaction: Interaction):
        await interaction.response.send_message(
            "✅ Your volunteer application has been submitted!", ephemeral=True
        )
        channel = interaction.client.get_channel(volunteer_channel_id)
        if channel:
            await channel.send(
                f"📝 **New Volunteer Application**\n"
                f"**From:** {interaction.user.display_name}\n"
                f"**Email:** {self.email.value}\n"
                f"**Age:** {self.age.value}\n"
                f"**Timezone:** {self.timezone.value}\n"
                f"**Positions:** {self.positions.value}\n"
                f"**Agreed to volunteer:** {self.volunteer_agree.value}"
            )

# === Main Menu View ===
class MainMenuView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Volunteer Application", style=discord.ButtonStyle.primary, custom_id="option_volunteer")
    async def option_volunteer(self, interaction: Interaction, button: ui.Button):
        await interaction.response.send_modal(VolunteerApplicationModal())


@app_commands.command(name="volunteer", description="Apply to be a volunteer application form")
async def slash_volunteer(interaction: Interaction):
    await interaction.response.send_modal(VolunteerApplicationModal())

# === Command Registration ===
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    await setup_commands()
    try:
        guild = discord.Object(id=GUILD_ID)
        synced = await bot.tree.sync(guild=guild)
        print(f"✅ Synced {len(synced)} command(s) to server")
    except Exception as e:
        print(f"❌ Sync failed: {e}")

async def setup_commands():
    guild = discord.Object(id=GUILD_ID)
    bot.tree.add_command(slash_volunteer, guild=guild)

bot.run("xxxxxxxxxxxxxxxx")  # Replace with your actual token (never share this publicly)
