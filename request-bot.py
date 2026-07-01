import discord
from discord.ext import commands
from discord import app_commands, Interaction, ui

GUILD_ID = 1266385936711811183
request_channel_id = 1352077885715779675

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# === Modal for Shout Out ===
class ShoutoutRequestModal(ui.Modal, title="🎶 **Shout Out Request**"):
    recipient_name = ui.TextInput(label="Recipient Name", placeholder="Enter name of Recipient", required=True)
    message = ui.TextInput(label="Message", placeholder="Enter Shout Out Message", required=True)

    async def on_submit(self, interaction: Interaction):
        await interaction.response.send_message(
            f"📣 **Shout Out Requested!**\n"
            f"**Recipient Name:** {self.recipient_name.value}\n"
            f"**Message:** {self.message.value}\n",
            ephemeral=True
        )
        channel = interaction.client.get_channel(request_channel_id)
        if channel:
            await channel.send(
                f"📣 **Shout Out Requested!**\n"
                f"**From:** {interaction.user.display_name}\n"
                f"**To:** {self.recipient_name.value}\n"
                f"**Message:** {self.message.value}"
            )

# === Modal for Song Request ===
class SongRequestModal(ui.Modal, title="🎶 **Song Requested**"):
    song_title = ui.TextInput(label="Song Title", placeholder="Enter the song title", required=True)
    artist = ui.TextInput(label="Artist", placeholder="Enter artist name", required=True)
    link = ui.TextInput(label="Song Link", placeholder="Paste YouTube or Spotify link", required=False)

    async def on_submit(self, interaction: Interaction):
        await interaction.response.send_message(
            f"🎵 **Song Requested!**\n"
            f"**Title:** {self.song_title.value}\n"
            f"**Artist:** {self.artist.value}\n"
            f"**Link:** {self.link.value or 'N/A'}",
            ephemeral=True
        )
        channel = interaction.client.get_channel(request_channel_id)
        if channel:
            await channel.send(
                f"🎵 **Song Requested!**\n"
                f"**From:** {interaction.user.display_name}\n"
                f"**Title:** {self.song_title.value}\n"
                f"**Artist:** {self.artist.value}\n"
                f"**Link:** {self.link.value or 'N/A'}"
            )

# === Modal for Song Dedication ===
class SongDedicationRequestModal(ui.Modal, title="🎶 Song Requested"):
    song_title = ui.TextInput(label="Song Title", placeholder="Enter the song title", required=True)
    artist = ui.TextInput(label="Artist", placeholder="Enter artist name", required=True)
    link = ui.TextInput(label="Song Link", placeholder="Paste YouTube or Spotify link", required=False)
    message = ui.TextInput(label="Dedication Message", placeholder="Enter your Dedication Message", required=False)
    recipient_name = ui.TextInput(label="Dedication Recipient", placeholder="Enter Your Dedication Recipient", required=False)

    async def on_submit(self, interaction: Interaction):
        await interaction.response.send_message(
            f"🎤 **Dedication Song Requested!**\n"
            f"**Title:** {self.song_title.value}\n"
            f"**Artist:** {self.artist.value}\n"
            f"**Link:** {self.link.value or 'N/A'}\n"
            f"**Recipient:** {self.recipient_name.value or 'N/A'}\n"
            f"**Message:** {self.message.value or 'N/A'}",
            ephemeral=True
        )
        channel = interaction.client.get_channel(request_channel_id)
        if channel:
            await channel.send(
                f"🎤 **Dedication Song Requested!**\n"
                f"**From:** {interaction.user.display_name}\n"
                f"**Title:** {self.song_title.value}\n"
                f"**Artist:** {self.artist.value}\n"
                f"**Link:** {self.link.value or 'N/A'}\n"
                f"**Recipient:** {self.recipient_name.value or 'N/A'}\n"
                f"**Message:** {self.message.value or 'N/A'}"
            )

# === Main Menu View ===
class MainMenuView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Song", style=discord.ButtonStyle.primary, custom_id="option_1")
    async def option_1(self, interaction: Interaction, button: ui.Button):
        await interaction.response.send_modal(SongRequestModal())

    @ui.button(label="Shout Out", style=discord.ButtonStyle.success, custom_id="option_2")
    async def option_2(self, interaction: Interaction, button: ui.Button):
        await interaction.response.send_modal(ShoutoutRequestModal())

    @ui.button(label="Dedication Song", style=discord.ButtonStyle.danger, custom_id="option_3")
    async def option_3(self, interaction: Interaction, button: ui.Button):
        await interaction.response.send_modal(SongDedicationRequestModal())

# === Command Definitions ===
@app_commands.command(name="request", description="Open the song request menu")
async def slash_request(interaction: Interaction):
    await interaction.response.send_message("Song request menu opened!", view=MainMenuView(), ephemeral=True)

@app_commands.context_menu(name="Request Song")
async def open_context_menu(interaction: Interaction, user: discord.User):
    await interaction.response.send_message(f"Requesting a song for {user.mention}!", view=MainMenuView(), ephemeral=True)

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
    bot.tree.add_command(slash_request, guild=guild)
    bot.tree.add_command(open_context_menu, guild=guild)

bot.run("xxxxxxxxxxxxxxxx")  # Replace with your actual token (never share this publicly)
