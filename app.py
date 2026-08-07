import discord
from discord.ext import commands
import json
import os
import io
import urllib.parse
import aiohttp
import random
import asyncio
import html  
from datetime import datetime, timedelta  

# 1. Setup Intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True 

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
# 🔓 Place this right under where you define 'bot = commands.Bot(...)'
import discord
from discord.ext import commands
import json
import traceback

# 1. BOT SETUP & INTENTS
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
bot.remove_command('help')  # Unlinks Discord's default help layout

# 2. CONFIGURATION DATABASE HELPERS
def load_config_data():
    try:
        with open("server_configs.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_config_data(data):
    with open("server_configs.json", "w") as f:
        json.dump(data, f, indent=4)

# ==========================================
# 🛒 DANK MEMER STYLE FISHING SHOP CATALOG
# ==========================================
# =========================================================
# 📦 MASSIVE SYSTEM ITEM REGISTRY (TIER-BASED LOOT MATRIX)
# =========================================================
ITEMS_REGISTRY = {
    # 🎣 SHOP UPGRADE GEAR
    "fiberglass": {"name": "🎣 Fiberglass Rod", "buy_cost": 250, "sell_cost": 125, "tier": "rod"},
    "titanium": {"name": "🔱 Titanium Rod", "buy_cost": 1000, "sell_cost": 500, "tier": "rod"},
    "thunder": {"name": "⚡ GGS Thunder", "buy_cost": 5000, "sell_cost": 2500, "tier": "rod"},
    
    # 🗑️ JUNK TIER (Low Value Trash)
    "boot": {"name": "👟 Old Soggy Boot", "buy_cost": None, "sell_cost": 10, "tier": "junk"},
    "can": {"name": "🥫 Rusted Aluminum Can", "buy_cost": None, "sell_cost": 15, "tier": "junk"},
    "seaweed": {"name": "🌿 Tangled Seaweed", "buy_cost": None, "sell_cost": 8, "tier": "junk"},
    "driftwood": {"name": "🪵 Broken Driftwood", "buy_cost": None, "sell_cost": 12, "tier": "junk"},
    
    # 🐟 COMMON TIER (Basic Catch)
    "bass": {"name": "🐟 Common Bass", "buy_cost": None, "sell_cost": 40, "tier": "common"},
    "goldfish": {"name": "🐠 Shiny Goldfish", "buy_cost": None, "sell_cost": 45, "tier": "common"},
    "minnow": {"name": "🐟 Tiny Minnow", "buy_cost": None, "sell_cost": 30, "tier": "common"},
    "bluegill": {"name": "🐟 Sunken Bluegill", "buy_cost": None, "sell_cost": 35, "tier": "common"},
    
    # 🍁 UNCOMMON TIER (Mid-Grade Catch)
    "salmon": {"name": "🐟 Pink Salmon", "buy_cost": None, "sell_cost": 80, "tier": "uncommon"},
    "trout": {"name": "🐟 Rainbow Trout", "buy_cost": None, "sell_cost": 95, "tier": "uncommon"},
    "catfish": {"name": "🐟 Muddy Catfish", "buy_cost": None, "sell_cost": 110, "tier": "uncommon"},
    
    # 🔮 RARE TIER (High Value Catch)
    "clownfish": {"name": "🐠 Exotic Clownfish", "buy_cost": None, "sell_cost": 220, "tier": "rare"},
    "eel": {"name": "🐍 Electric Eel", "buy_cost": None, "sell_cost": 275, "tier": "rare"},
    "puffer": {"name": "🐡 Spiky Pufferfish", "buy_cost": None, "sell_cost": 240, "tier": "rare"},
    
    # 🚨 LEGENDARY TIER (Jackpot Catch)
    "shark": {"name": "🦈 Legendary Golden Shark", "buy_cost": None, "sell_cost": 850, "tier": "legendary"},
    "kraken": {"name": "🐙 Mythic Kraken Tentacle", "buy_cost": None, "sell_cost": 1300, "tier": "legendary"},
    "whale": {"name": "🐋 Ancient Blue Whale", "buy_cost": None, "sell_cost": 1600, "tier": "legendary"}
}
def setup_user_profile(all_data, user_id):
    """Helper routine ensuring structure initialization & backward-compatibility migration."""
    if user_id not in all_data:
        all_data[user_id] = {"xp": 0, "level": 1, "coins": 100, "inventory": {}}
    
    # Migrate old list-based inventory schemas to dictionary structures on the fly
    if "inventory" not in all_data[user_id] or isinstance(all_data[user_id]["inventory"], list):
        old_list = all_data[user_id].get("inventory", [])
        all_data[user_id]["inventory"] = {}
        for item_name in old_list:
            for item_id, details in ITEMS_REGISTRY.items():
                if details["name"] == item_name:
                    all_data[user_id]["inventory"][item_id] = 1
    return all_data[user_id]
class ShopDropdown(discord.ui.Select):
    def __init__(self, ctx):
        self.ctx = ctx
        options = []
        
        # Pull only buyable utility rods from the unified registry matrix
        for item_id, details in ITEMS_REGISTRY.items():
            if details.get("buy_cost") is not None:
                options.append(discord.SelectOption(
                    label=details["name"],
                    value=item_id,
                    description=f"Cost: 🪙 {details['buy_cost']} | Resell Value: 🪙 {details['sell_cost']}"
                ))

        super().__init__(
            placeholder="🛒 Tap here to select an item to buy...",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        # Security Guardrail: Only the user who executed !shop can interact with it
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message(
                "❌ This market instance belongs to someone else! Type `!shop` to open your own.", 
                ephemeral=True
            )
            return

        item_id = self.values[0]
        item = ITEMS_REGISTRY[item_id]
        
        all_data = load_level_data()
        profile = setup_user_profile(all_data, str(interaction.user.id))
        inv = profile["inventory"]

        # 1. Validation: Check for duplicate rod tier acquisitions
        if item["tier"] == "rod" and item_id in inv and inv[item_id] > 0:
            await interaction.response.send_message(
                f"❌ Transaction Revoked: You already permanently own the **{item['name']}**!", 
                ephemeral=True
            )
            return

        # 2. Validation: Financial check
        current_wallet = profile.get("coins", 100)
        if current_wallet < item["buy_cost"]:
            await interaction.response.send_message(
                f"❌ Transaction Revoked: Insufficient balance. You need 🪙 **{item['buy_cost']}** GG Coins.", 
                ephemeral=True
            )
            return

        # 3. Execution: Deduct currency and transfer the item asset
        profile["coins"] -= item["buy_cost"]
        inv[item_id] = 1
        save_level_data(all_data)

        # Disable the drop-down selector instantly to completely prevent double-click transaction bugs
        self.disabled = True
        
        # Construct success statement display layout
        embed = discord.Embed(
            title="🛍️ Transaction Processed Successfully!",
            description=f"You successfully purchased **{item['name']}** from the global market grid.",
            color=discord.Color.green()
        )
        embed.add_field(name="Wallet Debit", value=f"🪙 -{item['buy_cost']} GG Coins", inline=True)
        embed.add_field(name="Updated Balance", value=f"🪙 {profile['coins']} GG Coins", inline=True)
        embed.set_footer(text="Open your backpack with !inventory to view active utility arrays.")

        # Re-render the message matrix inline
        await interaction.response.edit_message(embed=embed, view=self.view)


class ShopView(discord.ui.View):
    def __init__(self, ctx):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.add_item(ShopDropdown(ctx))
        self.message = None

    async def on_timeout(self):
        """Disables the drop-down component cleanly if the user goes AFK."""
        for item in self.children:
            item.disabled = True
        try:
            if self.message:
                await self.message.edit(view=self)
        except Exception:
            pass
        
# 3. 🔔 SELF-ASSIGNABLE PING ROLES UI COMPONENTS
class PingRoleSelect(discord.ui.Select):
    """The dropdown menu containing self-assignable notification roles."""
    def __init__(self):
        options = [
            discord.SelectOption(label="Announcements", description="Get pinged for major server announcements", emoji="📢", value="Announcements"),
            discord.SelectOption(label="Events & Game Nights", description="Get pinged for community events", emoji="🎉", value="Events"),
            discord.SelectOption(label="Bot Updates", description="Get pinged for new features and patches", emoji="⚙️", value="Updates")
        ]
        # custom_id must remain identical for persistence to survive restarts
        super().__init__(
            placeholder="Choose your notification roles...", 
            min_values=1, 
            max_values=1, 
            custom_id="persistent_ping_select", 
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True) # Instantly stop interaction timeouts
        selected_value = self.values[0]

        try:
            role = discord.utils.get(interaction.guild.roles, name=selected_value)
            
            # Auto-create the role if it doesn't exist in the guild yet
            if not role:
                try:
                    role = await interaction.guild.create_role(name=selected_value, mentionable=True)
                except discord.Forbidden:
                    await interaction.followup.send("❌ I lack the global **Manage Roles** permission to create this role.", ephemeral=True)
                    return

            # Toggle assignment logic
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                await interaction.followup.send(f"🔕 **Roles Updated:** Removed {role.mention}.", ephemeral=True)
            else:
                await interaction.user.add_roles(role)
                await interaction.followup.send(f"🔔 **Roles Updated:** Added {role.mention}! You will now be pinged.", ephemeral=True)

        except discord.Forbidden:
            await interaction.followup.send(f"❌ **Permission Error:** Move my bot role *above* the **{selected_value}** role in Server Settings!", ephemeral=True)
        except Exception as e:
            traceback.print_exc()
            await interaction.followup.send("❌ An internal error occurred.", ephemeral=True)


class PingRoleView(discord.ui.View):
    """Persistent container ensuring the dropdown survives bot reboots."""
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(PingRoleSelect())


# 4. 🚀 CORE SYSTEM EVENTS
@bot.event
async def on_ready():
    # Force registration of the persistent dropdown listener layout
    bot.add_view(PingRoleView())
    print(f"🌟 System Online: Logged in as {bot.user.name}")
    print("🔒 Persistent view parameters loaded into memory core.")


@bot.event
async def on_member_join(member):
    """Triggers the exact millisecond a new user joins the server guild."""
    configs = load_config_data()
    role_id = configs.get(str(member.guild.id))
    
    if not role_id:
        return  # No auto-role configured yet

    role = member.guild.get_role(int(role_id))
    if role:
        try:
            await member.add_roles(role)
            print(f"✅ Automatically assigned {role.name} to joining member {member.name}")
        except discord.Forbidden:
            print(f"❌ Auto-Role Failed: Bot role must be dragged HIGHER than {role.name} in settings.")


# 5. ⚙️ MANAGEMENT & UTILITY COMMANDS


@bot.command()
async def help(ctx):
    """Launches the central help directory dashboard featuring the bot's wide profile banner."""
    embed = discord.Embed(
        title="🤖 ggs.bot | System Control Matrix",
        description="Welcome to the main directory. Use the categorized listings below to navigate all active modules.",
        color=discord.Color.blurple()
    )

    # ⚙️ Category 1: Configurations
    embed.add_field(
        name="⚙️ Admin & Server Configurations",
        value=(
                        "`!setuppingpanel` - Deploys the persistent ping selection panel.\n"
            "`!setlogs #channel` - Sets the server target moderation log channel.\n"
            "`!addword <word>` | `!removeword <word>` - Manage server chat filtering filters.\n"
            "`!lists` - Review all active word blocks."
        ),
        inline=False
    )

    # 🔨 Category 2: Moderation
    embed.add_field(
        name="🔨 Moderation Systems",
        value=(
            "`!kick @user <reason>` - Kick problematic individuals from the server.\n"
            "`!ban @user <reason>` - Execute a hard ban action against a member.\n"
            "`!timeout @user <mins> <reason>` - Explicitly mute profiles on a timed loop configuration."
        ),
        inline=False
    )

    # 💰 Category 3: Economy & Games
    embed.add_field(
        name="💰 Games & Economy Integration",
        value=(
            "`!lb` / `!leaderboard` / '!top' - View the richest mini-game masters.\n"
            "`!balance [@user]` - Review coin holdings balance metrics.\n"
            "`!daily` - Claim your daily 50 GG Coin allowance.\n"
            "`!coinflip <amount>` - Bet against a 50/50 spin balance logic.\n"
            "`!roulette <amount> <color>` - Risk coins choosing Red, Black, or Green.\n"
            "`!steal @user` - Attempt an explicit vault heist operation against another member.\n"
            "`!fish` - Drop a lines hook out to grab random items, XP, and cash payouts.\n"
            "`!trivia` - Respond with True or False inside the quiz channel layout.\n"
            "`!guess` - Participate in a numerical random guessing loop engine."
        ),
        inline=False
    )

    # 🔍 Category 4: OS Utilities
    embed.add_field(
        name="🔍 Utilities & AI Integration",
        value=(
            "`!search <query>` - Pulls concise summaries via Wikipedia and Gemini.\n"
            "`!generate <prompt>` - Formulates full custom generative AI art visuals.\n"
            "`!serverinfo` - Run metric processing analyzing the server layout profile.\n"
            "`!whois [@user]` - Decrypt account profile IDs and avatar details.\n"
            "`!help` - Launches this interactive embed system information matrix."
        ),
        inline=False
    )

    # 🖼️ FETCH THE ACTUAL BOT PROFILE WIDE BANNER VIA CDN API CALLS
    try:
        bot_user = await bot.fetch_user(bot.user.id)
        if bot_user.banner:
            embed.set_image(url=bot_user.banner.url)
        else:
            embed.set_footer(text=f"Requested by {ctx.author.name} | Tip: Set an App Profile Banner inside the Developer Portal!", icon_url=ctx.author.display_avatar.url)
    except Exception:
        embed.set_footer(text=f"Requested by {ctx.author.name}", icon_url=ctx.author.display_avatar.url)

    await ctx.send(embed=embed)


# 6. APPLICATION STARTUP

# File names configurations
LOGS_FILE = "logs.txt"          
WORDS_FILE = "banned_words.json" 
SHOP_FILE = "shop_configs.json"
DATA_FILE = "levels.json"          # Unified economy mapping
CONFIG_FILE = "server_configs.json"
BANNED_WORDS_FILE = "banned_words.json"

# --- 🔒 DATA PERSISTENCE HELPERS ---

def load_config_data():
    if not os.path.exists(CONFIG_FILE): return {}
    try:
        with open(CONFIG_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return {}

def save_config_data(data):
    with open(CONFIG_FILE, "w") as f: json.dump(data, f, indent=4)

def load_banned_words():
    if not os.path.exists(BANNED_WORDS_FILE): return {}
    try:
        with open(BANNED_WORDS_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return {}

def contains_banned_words(guild_id, text):
    if not text: return False
    all_banned = load_banned_words()
    server_blacklist = all_banned.get(str(guild_id), [])
    text_lower = text.lower()
    for word in server_blacklist:
        if word.lower() in text_lower:
            return True
    return False

def load_level_data():
    if not os.path.exists(DATA_FILE): return {}
    try:
        with open(DATA_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return {}

def save_level_data(data):
    with open(DATA_FILE, "w") as f: json.dump(data, f, indent=4)

def load_all_banned_words():
    if not os.path.exists(WORDS_FILE): return {}
    try:
        with open(WORDS_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return {}

def save_all_banned_words(data):
    with open(WORDS_FILE, "w") as f: json.dump(data, f, indent=4)

def load_log_channels():
    if not os.path.exists(LOGS_FILE): return {}
    try:
        with open(LOGS_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return {}

def save_log_channels(data):
    with open(LOGS_FILE, "w") as f: json.dump(data, f, indent=4)
def load_config_data():
    try:
        with open("server_configs.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_config_data(data):
    with open("server_configs.json", "w") as f:
        json.dump(data, f, indent=4)


# --- 🛡️ NEW: VERIFICATION SYSTEM DISCORD COMPONENTS ---
# Placing these here avoids NameError exceptions since the script interprets top-down.

@bot.command()
class PingRoleSelect(discord.ui.Select):
    """The dropdown menu containing the self-assignable notification roles."""
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Announcements", 
                description="Get pinged for major server announcements", 
                emoji="📢", 
                value="Announcements"
            ),
            discord.SelectOption(
                label="Events & Game Nights", 
                description="Get pinged for community events", 
                emoji="🎉", 
                value="Events"
            ),
            discord.SelectOption(
                label="Bot Updates", 
                description="Get pinged for new features and patches", 
                emoji="⚙️", 
                value="Updates"
            )
        ]
        # CRUCIAL: custom_id must be set for the dropdown to remain persistent
        super().__init__(
            placeholder="Choose your notification roles...", 
            min_values=1, 
            max_values=1, 
            custom_id="persistent_ping_select", 
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        
        # Look for a role matching the selected option name
        role = discord.utils.get(interaction.guild.roles, name=selected_value)
        
        # Safety Fail-safe: If the role doesn't exist in the server yet, create it automatically
        if not role:
            try:
                role = await interaction.guild.create_role(name=selected_value, mentionable=True)
            except discord.Forbidden:
                await interaction.response.send_message(
                    "❌ I don't have permission to manage or create roles. Check my hierarchy!", 
                    ephemeral=True
                )
                return

        # Toggle Logic: If they have it, strip it. If they don't, grant it.
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(
                f"🔕 **Roles Updated:** Removed {role.mention}. You will no longer receive these pings.", 
                ephemeral=True
            )
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(
                f"🔔 **Roles Updated:** Added {role.mention}! You will now be pinged for this category.", 
                ephemeral=True
            )


class PingRoleView(discord.ui.View):
    """The permanent holding container for the dropdown menu component."""
    def __init__(self):
        # timeout=None ensures the view never expires or breaks after restarts
        super().__init__(timeout=None)
        self.add_item(PingRoleSelect())


# --- 🛠️ SETUP COMMAND ---

@bot.command()
@commands.has_permissions(administrator=True)
async def setuppingpanel(ctx):
    """Spawns the permanent self-assignable notification panel."""
    embed = discord.Embed(
        title="🔔 Notification Preference Center",
        description=(
            "Want to stay in the loop without getting spammed?\n"
            "Use the dropdown selection tool below to customize your ping preferences.\n\n"
            "**Note:** Selecting a role you already possess will remove it from your profile."
        ),
        color=discord.Color.blurple()
    )
    
    await ctx.send(embed=embed, view=PingRoleView())


# --- ⚙️ STATIC DATA & MAPS ---

REPLY_TRIGGERS = {
    "ping": "Pong!", 
    "good": "bad", 
    "morning": "good morning to you",
}

REACTION_TRIGGERS = {
    "cool": "😎", 
    "awesome": "👍", 
    "morning": "☀️",
    "evening": "🌇", 
    "night": "🌙"
}

DEFAULT_BANNED_WORDS = ['add your banned words']

def get_server_banned_words(guild_id: str):
    all_data = load_all_banned_words()
    if guild_id not in all_data: return DEFAULT_BANNED_WORDS
    return all_data[guild_id]


# --- 🚀 ENGINE INITIALIZATION ---

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')

    await bot.change_presence(activity=discord.Game(name="!help | !fish | !search"))
    print("Born ready, ggs")


@bot.event
async def on_member_join(member):
    try:
        await member.send(f"Welcome to the server, {member.name}! Applause for joining the server.")
    except discord.Forbidden:
        print(f"Could not DM {member.name}. Sorry.")


# --- MAIN MESSAGE HANDLER ---
@bot.event
async def on_message(message):
    if message.author.bot: return

    # 1. PER-SERVER MODERATION CHECK
    if message.guild:
        message_content_lower = message.content.lower()
        guild_id = str(message.guild.id)
        current_banned_words = get_server_banned_words(guild_id)
        
        for word in current_banned_words:
            if word in message_content_lower:
                if message.author.id == message.guild.owner_id: break
                if message.author.top_role >= message.guild.me.top_role: break
                try:
                    await message.delete()
                    await message.author.kick(reason=f"Used banned word: {word}")
                    await message.channel.send(f"{message.author.mention} was kicked for using prohibited language.")
                    return 
                except discord.Forbidden: return

    # 2. XP & ECONOMY CORE SYSTEM
    if message.guild:
        user_id = str(message.author.id)
        users = load_level_data()
        
        if user_id not in users:
            users[user_id] = {"xp": 0, "level": 1, "coins": 100, "last_daily": ""}
        
        if "coins" not in users[user_id]: users[user_id]["coins"] = 100
        if "last_daily" not in users[user_id]: users[user_id]["last_daily"] = ""
        
        users[user_id]["xp"] += 5
        xp_needed = users[user_id]["level"] * 50
        
        if users[user_id]["xp"] >= xp_needed:
            users[user_id]["level"] += 1
            users[user_id]["xp"] -= xp_needed
            users[user_id]["coins"] += 10  
            await message.channel.send(f"🎉 GG {message.author.mention}, you reached **Level {users[user_id]['level']}** and earned 🪙 **10 GG Coins**!")
        save_level_data(users)

    # 3. WORD TRIGGERS
    message_content_lower = message.content.lower()
    for trigger, reply in REPLY_TRIGGERS.items():
        if trigger in message_content_lower: await message.channel.send(reply)

    for trigger, emoji in REACTION_TRIGGERS.items():
        if trigger in message_content_lower: await message.add_reaction(emoji)

    await bot.process_commands(message)


# --- 🪙 ECONOMY SYSTEM COMMANDS ---
@bot.command(aliases=["leaderboard", "top"])
async def lb(ctx):
    """Displays the top 10 richest mini-game masters on the server."""
    users = load_level_data()
    
    if not users:
        await ctx.send("❌ The economy database is currently empty! Play some mini-games to get started.")
        return

    sorted_users = sorted(users.items(), key=lambda item: item[1].get("coins", 0), reverse=True)
    top_10 = sorted_users[:10]
    
    embed = discord.Embed(title="🏆 GG Coins & Mini-Game Leaderboard", color=discord.Color.gold())
    if ctx.guild.icon: embed.set_thumbnail(url=ctx.guild.icon.url)

    leaderboard_text = ""
    for rank, (user_id, data) in enumerate(top_10, start=1):
        if rank == 1: medal = "🥇"
        elif rank == 2: medal = "🥈"
        elif rank == 3: medal = "🥉"
        else: medal = f"**#{rank}**"
            
        try:
            member = ctx.guild.get_member(int(user_id)) or await bot.fetch_user(int(user_id))
            name = member.display_name if member else f"Unknown User ({user_id})"
        except Exception:
            name = f"Left Server ({user_id})"
            
        coins = data.get("coins", 100)
        level = data.get("level", 1)
        leaderboard_text += f"{medal} **{name}** • 🪙 `{coins:,}` coins • Lvl `{level}`\n"

    embed.description = f"The top players grinding out `!fish`, `!trivia`, and `!roulette`:\n\n{leaderboard_text}"
    embed.set_footer(text=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command()
async def balance(ctx, member: discord.Member = None):
    """Check your own or another user's GG Coin balance."""
    member = member or ctx.author
    if member.bot: return
    users = load_level_data()
    user_id = str(member.id)
    coins = users.get(user_id, {}).get("coins", 100)
    await ctx.send(f"🪙 {member.display_name} has **{coins} GG Coins**.")

@bot.command()
async def daily(ctx):
    """Claim your daily 50 GG Coin allowance."""
    users = load_level_data()
    user_id = str(ctx.author.id)
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    if user_id not in users:
        users[user_id] = {"xp": 0, "level": 1, "coins": 100, "last_daily": ""}
        
    if users[user_id].get("last_daily") == today:
        await ctx.send("❌ You've already claimed your daily reward today! Come back tomorrow.")
        return
        
    users[user_id]["coins"] += 50
    users[user_id]["last_daily"] = today
    save_level_data(users)
    await ctx.send(f"🪙 **+50 GG Coins** added to your account, {ctx.author.mention}! Total balance: {users[user_id]['coins']}.")

@bot.command()
async def coinflip(ctx, amount: str):
    """Gamble an amount of coins on a 50/50 flip."""
    users = load_level_data()
    user_id = str(ctx.author.id)
    
    if user_id not in users or users[user_id].get("coins", 100) <= 0:
        await ctx.send("❌ You don't have any coins to gamble!")
        return
        
    current_coins = users[user_id]["coins"]
    if amount.lower() == "all":
        bet = current_coins
    else:
        try: bet = int(amount)
        except ValueError:
            await ctx.send("❌ Please provide a valid number or type `all`.")
            return
            
    if bet <= 0:
        await ctx.send("❌ You must bet at least 1 GG Coin.")
        return
    if bet > current_coins:
        await ctx.send(f"❌ You can't bet more than you own! Your current balance is **{current_coins}**.")
        return
        
    if random.choice([True, False]):
        users[user_id]["coins"] += bet
        await ctx.send(f"🎰 **GGs!** {ctx.author.mention}, your bet doubled! You gained 🪙 **{bet}** coins.")
    else:
        users[user_id]["coins"] -= bet
        await ctx.send(f"📉 **Nah mate!** {ctx.author.mention}, you lost 🪙 **{bet}** coins. Better luck next time!")
    save_level_data(users)

@bot.command()
async def roulette(ctx, amount: str, color: str):
    """Play Casino Roulette."""
    all_data = load_level_data()
    user_id = str(ctx.author.id)
    color = color.lower().strip()

    if user_id not in all_data:
        all_data[user_id] = {"xp": 0, "level": 1, "coins": 100, "last_daily_time": 0.0}

    current_coins = all_data[user_id].get("coins", 100)
    if current_coins <= 0:
        await ctx.send("❌ Your too poor to even gamble!")
        return

    if amount.lower() == "all": 
        bet = current_coins
    else:
        try: bet = int(amount)
        except ValueError:
            await ctx.send("❌ **Invalid Format.** Use: `!roulette <amount> <color>`")
            return

    if bet <= 0 or bet > current_coins:
        await ctx.send("❌ Invalid bet asset amount range.")
        return

    if color not in ["red", "black", "green"]:
        await ctx.send("❌ Choose a valid color outcome: `red`, `black`, or `green`.")
        return

    roll_number = random.randint(0, 36)
    winning_color = "green" if roll_number == 0 else ("black" if roll_number % 2 == 0 else "red")
    emojis = {"green": "🟢", "red": "🔴", "black": "⚫"}
    
    await ctx.send(f"🎰 Spinning the wheel... The ball settles on: **{emojis[winning_color]} {roll_number} ({winning_color.upper()})**!")

    if color == winning_color:
        payout = bet * 14 if winning_color == "green" else bet
        all_data[user_id]["coins"] += payout
        await ctx.send(f"✅ **GGs!** Reward added: **+🪙 {payout}** GG Coins.")
    else:
        all_data[user_id]["coins"] -= bet
        await ctx.send(f"📉 **No way!** Lost **🪙 {bet}** GG Coins. Balance remaining: **{all_data[user_id]['coins']}**")
    save_level_data(all_data)

@roulette.error
async def roulette_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ **Incorrect Usage!** Format: `!roulette <amount> <color>`")


# --- MINI-GAMES SECTION ---

@bot.command()
@commands.cooldown(1, 3600, commands.BucketType.user) 
async def steal(ctx, target: discord.Member):
    """Attempt a high-stakes heist on a player."""
    if target.bot or target.id == ctx.author.id:
        ctx.command.reset_cooldown(ctx)
        return

    all_data = load_level_data()
    thief_id = str(ctx.author.id)
    victim_id = str(target.id)

    if thief_id not in all_data: all_data[thief_id] = {"xp": 0, "level": 1, "coins": 100}
    if victim_id not in all_data: all_data[victim_id] = {"xp": 0, "level": 1, "coins": 100}

    thief_balance = all_data[thief_id].get("coins", 100)
    victim_balance = all_data[victim_id].get("coins", 100)

    if victim_balance < 20 or thief_balance < 10:
        await ctx.send("❌ Source has insufficient balance, don't waste your time.")
        ctx.command.reset_cooldown(ctx)
        return

    await ctx.send(f"🥷 {ctx.author.mention} is planning an absolute heist on {target.mention}'s vault...")
    await asyncio.sleep(2) 

    if random.random() < 0.35:
        stolen_amount = int(victim_balance * 0.60)  
        all_data[victim_id]["coins"] -= stolen_amount
        all_data[thief_id]["coins"] += stolen_amount
        await ctx.send(f"🫨 **GGS, my man!** Cleaned out 💰 **{stolen_amount} GG Coins** from {target.mention}!")
    else:
        fine_amount = int(thief_balance * 0.80)
        all_data[thief_id]["coins"] -= fine_amount
        await ctx.send(f"🚨 **No Way!** The police seized **🪙 {fine_amount} GG Coins** as a fine.")
    save_level_data(all_data)

@steal.error
async def steal_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"🚨 **Too much heat!** Try again in **{int(error.retry_after // 60)} minutes**.")

@bot.command()
@commands.cooldown(1, 45, commands.BucketType.user) 
async def fish(ctx):
    """Rolls a dynamic rarity tier based on gear, then grabs a completely random item from that tier."""
    all_data = load_level_data()
    profile = setup_user_profile(all_data, str(ctx.author.id))
    inv = profile["inventory"]

    
    tiers_pool = ["junk", "common", "uncommon", "rare", "legendary"]
    
    
    catch_weights = [30, 40, 18, 10, 2]
    active_gear = "Standard Stick"

    
    if "thunder" in inv and inv["thunder"] > 0:
        catch_weights = [0, 10, 20, 25, 60]   
        active_gear = "⚡ GGS Thunder Rod"
    elif "titanium" in inv and inv["titanium"] > 0:
        catch_weights = [5, 20, 35, 25, 15]  
        active_gear = "🔱 Titanium Fishing Rod"
    elif "fiberglass" in inv and inv["fiberglass"] > 0:
        catch_weights = [15, 35, 30, 15, 5]   
        active_gear = "🎣 Fiberglass Fishing Rod"

 
    selected_tier = random.choices(tiers_pool, weights=catch_weights, k=1)[0]

    
    possible_items = [item_id for item_id, details in ITEMS_REGISTRY.items() if details["tier"] == selected_tier]
    
    
    if not possible_items:
        selected_id = "bass"
        selected_tier = "common"
    else:
       
        selected_id = random.choice(possible_items)

    item_details = ITEMS_REGISTRY[selected_id]

 
    inv[selected_id] = inv.get(selected_id, 0) + 1
    
    
    xp_map = {"junk": 2, "common": 5, "uncommon": 12, "rare": 25, "legendary": 65}
    xp_gained = xp_map[selected_tier]
    
    profile["xp"] += xp_gained
    save_level_data(all_data)


    if selected_tier == "junk":
        title_display = "🗑️ Trash Reeled In..."
        embed_color = discord.Color.red()
        desc = f"Unlucky! You pulled back your line and found a **{item_details['name']}** tangled in trash."
    elif selected_tier == "legendary":
        title_display = "🚨 SON OF GGS! 🚨"
        embed_color = discord.Color.gold()
        desc = f"**THE SEAS SHAKE!** You successfully battled and hauled in a magnificent **{item_details['name']}**!!"
    elif selected_tier == "rare":
        title_display = "🔮 Rare Catch Secured!"
        embed_color = discord.Color.purple()
        desc = f"Awesome job! You pulled an elusive, glowing **{item_details['name']}** from the deep reef."
    else:
        title_display = "🐟 Successful Catch"
        embed_color = discord.Color.blurple()
        desc = f"You felt a tug and successfully landed a healthy **{item_details['name']}**."

    # Build and deploy dashboard metrics
    embed = discord.Embed(title=title_display, description=desc, color=embed_color)
    embed.add_field(
        name="Expedition Log", 
        value=f"• Item Caught: **{item_details['name']}**\n• Tier Rating: `{selected_tier.upper()}`\n• Liquidation Value: 🪙 `{item_details['sell_cost']}` Coins\n• Account Yield: ✨ `+{xp_gained}` XP", 
        inline=False
    )
    embed.set_footer(text=f"Gear Module: {active_gear} | Use: !sell {selected_id} to liquidate!")
    
    await ctx.send(embed=embed)

@fish.error
async def fish_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"🐟 **The fish are currently spooked!** Let the ripples calm down and try again in **{int(error.retry_after)} seconds**.")
@bot.command(aliases=["market", "store", "fishstore"])
async def shop(ctx):
    """Launches the clean, scannable dropdown market portal view."""
    all_data = load_level_data()
    profile = setup_user_profile(all_data, str(ctx.author.id))
    
    embed = discord.Embed(
        title="🎣 The Bait & Tackle Dropdown Market",
        description=(
            f"Welcome to the central utility hub, {ctx.author.mention}!\n\n"
            f"💰 **Your Current Balance:** 🪙 `{profile.get('coins', 100)}` GG Coins\n"
            "Use the interactive dropdown menu matrix below to safely acquire permanent fishing upgrades."
        ),
        color=discord.Color.blurple()
    )
    
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)
        
    embed.set_footer(text="Menu interaction window automatically times out after 60 seconds.")
    
    # Initialize the modern view matrix framework
    view = ShopView(ctx)
    view.message = await ctx.send(embed=embed, view=view)
@bot.command(aliases=["goods"])
async def sell(ctx, item_id: str, quantity: str = "1"):
    """Sell items from your inventory back to the market for GG Coins."""
    item_id = item_id.lower().strip()
    all_data = load_level_data()
    profile = setup_user_profile(all_data, str(ctx.author.id))
    inv = profile["inventory"]

    # 1. Validation: Does the item exist, and does the user own it?
    if item_id not in ITEMS_REGISTRY or item_id not in inv or inv[item_id] <= 0:
        await ctx.send(f"❌ You don't have any `{item_id}` instances in your inventory to sell!")
        return

    current_stock = inv[item_id]
    
    # 2. Parse the quantity (handles exact numbers or the "all" keyword)
    if quantity.lower() == "all":
        amt_to_sell = current_stock
    else:
        try:
            amt_to_sell = int(quantity)
        except ValueError:
            await ctx.send("❌ Please specify a valid number to sell, or type `all` (e.g., `!sell bass all`).")
            return

    # 3. Validation: Is the quantity math realistic?
    if amt_to_sell <= 0 or amt_to_sell > current_stock:
        await ctx.send(f"❌ Invalid amount! You only have **x{current_stock}** of that item.")
        return

    # 4. Processing: Calculate payout, deduct inventory, and credit the wallet
    payout = ITEMS_REGISTRY[item_id]["sell_cost"] * amt_to_sell
    inv[item_id] -= amt_to_sell
    profile["coins"] = profile.get("coins", 100) + payout
    
    save_level_data(all_data)

    await ctx.send(f"💰 **Transaction Successful!** You sold **x{amt_to_sell} {ITEMS_REGISTRY[item_id]['name']}** for 🪙 **{payout} GG Coins**!")

@bot.command()
async def guess(ctx):
    secret_number = random.randint(1, 100)
    await ctx.send(f"🎲 I'm thinking of a number between **1 and 100**. You have **30 seconds** to guess it!")
    def check(m): return m.channel == ctx.channel and m.author == ctx.author and m.content.isdigit()

    while True:
        try:
            guess_msg = await bot.wait_for('message', check=check, timeout=30.0)
            user_guess = int(guess_msg.content)
            if user_guess == secret_number:
                all_data = load_level_data()
                user_id = str(ctx.author.id)
                if user_id not in all_data: all_data[user_id] = {"xp": 0, "level": 1, "coins": 100}
                all_data[user_id]["coins"] += 30
                all_data[user_id]["xp"] += 15
                save_level_data(all_data)
                await ctx.send(f"🎉 **Correct!** The number was **{secret_number}**!\n💰 +🪙 **30 GG Coins**!")
                break
            await ctx.send("🔼 **Higher!**") if user_guess < secret_number else await ctx.send("🔽 **Lower!**")
        except asyncio.TimeoutError:
            await ctx.send(f"⏰ Time's up! The number was **{secret_number}**.")
            break

@bot.command()
async def trivia(ctx):
    async with aiohttp.ClientSession() as session:
        async with session.get("https://opentdb.com/api.php?amount=1&type=boolean") as resp:
            if resp.status != 200: return
            data = await resp.json()
            
    question_data = data["results"][0]
    question = html.unescape(question_data["question"])
    correct_answer = question_data["correct_answer"].lower()
    
    embed = discord.Embed(title="🧠 Server Trivia!", description=f"**{question}**\n\nType **True** or **False**!", color=discord.Color.gold())
    await ctx.send(embed=embed)
    def check(m): return m.channel == ctx.channel and m.content.lower() in ["true", "false"] and not m.author.bot

    try:
        ans_msg = await bot.wait_for('message', check=check, timeout=20.0)
        if ans_msg.content.lower() == correct_answer:
            all_data = load_level_data()
            u_id = str(ans_msg.author.id)
            if u_id not in all_data: all_data[u_id] = {"xp": 0, "level": 1, "coins": 100}
            all_data[u_id]["coins"] += 20
            all_data[u_id]["xp"] += 20
            save_level_data(all_data)
            await ctx.send(f"🏆 {ans_msg.author.mention} got it right! The answer was **{correct_answer.capitalize()}**.")
        else:
            await ctx.send(f"❌ Incorrect! It was actually **{correct_answer.capitalize()}**.")
    except asyncio.TimeoutError:
        await ctx.send(f"⏳ Time's up! The answer was **{correct_answer.capitalize()}**.")


# --- 🔍 WIKI & ARTIFICIAL INTELLIGENCE RESEARCH ---

@bot.command(aliases=["ask", "google"])
async def search(ctx, *, query: str):
    processing_msg = await ctx.send(f"🔍 *Searching **\"{query}\"**...*")
    encoded_query = urllib.parse.quote(query)
    claude_url = f"https://text.pollinations.ai/{encoded_query}?model=claude&system=You+are+Claude,+an+advanced,+nuanced,+and+helpful+AI."
    gemini_url = f"https://text.pollinations.ai/{encoded_query}?model=openai&system=You%20are%20Gemini%2C%20a%20highly%20intelligent%20concise%20AI."
    
    claude_text, gemini_text = "❌ No match found.", "❌ API Endpoint failure."
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(claude_url) as resp:
                if resp.status == 200: wiki_text = (await resp.json()).get("extract", claude_text)
        except Exception: pass
        try:
            async with session.get(gemini_url) as resp:
                if resp.status == 200: gemini_text = await resp.text()
        except Exception: pass

    embed = discord.Embed(title=f"🔎 Searched {query} in [secret] seconds", color=discord.Color.blurple())
    embed.add_field(name="📚 Claude Summary", value=wiki_text[:1024], inline=False)
    embed.add_field(name="♊ Gemini Summary", value=gemini_text[:1024], inline=False)
    await ctx.send(embed=embed)
    await processing_msg.delete()

@search.error
async def search_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ **Please provide the arguments required, duh!**")


# --- 📊 UTILITIES & CORE MODERATION COMMANDS ---

@bot.command()
async def serverinfo(ctx):
    if not ctx.guild: return
    guild = ctx.guild
    embed = discord.Embed(title=f"📊 {guild.name} Analysis", color=discord.Color.blurple())
    if guild.icon: embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="👑 Owner", value=f"<@{guild.owner_id}>", inline=True)
    embed.add_field(name="👥 Members", value=str(guild.member_count), inline=True)
    await ctx.send(embed=embed)

@bot.command()
async def whois(ctx, member: discord.Member = None):
    member = member or ctx.author
    embed = discord.Embed(title=f"👤 User Data: {member.display_name}", color=member.color)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="🆔 User ID", value=member.id, inline=True)
    await ctx.send(embed=embed)

@bot.command(aliases=["gen", "imagine"])
async def generate(ctx, *, prompt: str):
    processing_msg = await ctx.send(f"🎨 *Generating **\"{prompt}\"**...*")
    encoded_prompt = urllib.parse.quote(prompt)
    image_url = f"https://image.pollinations.ai/p/{encoded_prompt}?width=800&height=600&enhance=true"
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(image_url) as response:
                if response.status == 200:
                    data = await response.read()
                    image_file = discord.File(io.BytesIO(data), filename="ggsbot.png")
                    embed = discord.Embed(title="✨ Generation Complete", color=discord.Color.blurple())
                    embed.set_image(url="attachment://ai_generated.png")
                    await ctx.send(embed=embed, file=image_file)
                    await processing_msg.delete()
        except Exception:
            await processing_msg.edit(content="❌ Can't handle it, try again.")

@bot.command()
@commands.has_permissions(administrator=True)
async def addword(ctx, word: str):
    word = word.lower().strip()
    guild_id = str(ctx.guild.id)
    all_data = load_all_banned_words()
    if guild_id not in all_data: all_data[guild_id] = list(DEFAULT_BANNED_WORDS)
    if word in all_data[guild_id]: return
    all_data[guild_id].append(word)
    save_all_banned_words(all_data)
    await ctx.send(f"✅ Added `{word}` to server blacklist.")

@bot.command()
@commands.has_permissions(administrator=True)
async def removeword(ctx, word: str):
    word = word.lower().strip()
    guild_id = str(ctx.guild.id)
    all_data = load_all_banned_words()
    if guild_id not in all_data or word not in all_data[guild_id]: return
    all_data[guild_id].remove(word)
    save_all_banned_words(all_data)
    await ctx.send(f"✅ Removed `{word}` from server blacklist.")

@bot.command()
@commands.has_permissions(administrator=True)
async def lists(ctx):
    guild_id = str(ctx.guild.id)
    server_words = get_server_banned_words(guild_id)
    words_string = ", ".join(f"`{w}`" for w in server_words)
    embed = discord.Embed(title="🛡️ List of 'can't say it in here' Words", description=words_string, color=discord.Color.black())
    await ctx.send(embed=embed)

async def send_to_mod_log(guild, embed):
    log_data = load_log_channels()
    channel_id = log_data.get(str(guild.id))
    if channel_id:
        channel = guild.get_channel(int(channel_id))
        if channel: await channel.send(embed=embed)


@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason: str = "No reason provided"):
    if member.top_role >= ctx.guild.me.top_role or (member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id): return
    try:
        await member.kick(reason=reason)
        embed = discord.Embed(title="👢 Member Booted Out", color=discord.Color.brown())
        await ctx.send(embed=embed)
        await send_to_mod_log(ctx.guild, embed)
    except discord.Forbidden: pass

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason: str = "No reason provided"):
    if member.top_role >= ctx.guild.me.top_role or (member.top_role >= ctx.author.top_role and ctx.author.id != ctx.guild.owner_id): return
    try:
        await member.ban(reason=reason)
        embed = discord.Embed(title="🔨 Member Hammered", color=discord.Color.red())
        await ctx.send(embed=embed)
        await send_to_mod_log(ctx.guild, embed)
    except discord.Forbidden: pass

@bot.command()
@commands.has_permissions(moderate_members=True)
async def timeout(ctx, member: discord.Member, minutes: int, *, reason: str = "No reason provided"):
    if member.top_role >= ctx.guild.me.top_role or minutes <= 0: return
    try:
        await member.timeout(timedelta(minutes=minutes), reason=reason)
        embed = discord.Embed(title="🤫 Member Shushed", color=discord.Color.yellow())
        await ctx.send(embed=embed)
        await send_to_mod_log(ctx.guild, embed)
    except discord.Forbidden: pass

@bot.command()
@commands.has_permissions(administrator=True)
async def setlogs(ctx, channel: discord.TextChannel = None):
    channel = channel or ctx.channel
    data = load_log_channels()
    data[str(ctx.guild.id)] = channel.id
    save_log_channels(data)
    await ctx.send(f"📜 **Log channel configured to {channel.mention}!**")

bot.run('ENTER YOUR DISCORD TOKEN')
