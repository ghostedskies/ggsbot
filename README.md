# ⚡ GGS Fishing & Economy Discord Bot

A feature-rich, interactive Discord bot built with **Python** and **`discord.py` (v2.0+)**. Inspired by popular economy bots like *Dank Memer*, this bot features a complete multi-tier fishing mini-game, interactive UI dropdown market, player-to-player trading, JSON-backed inventory persistence, and server auto-role configuration.

---

## 🌟 Key Features

* 🎣 **Dynamic Fishing Expedition System**
  * Roll across **5 Rarity Tiers**: `Junk`, `Common`, `Uncommon`, `Rare`, and `Legendary`.
  * Pull unique items from a dynamic dictionary pool ranging from *Old Soggy Boots* to *Mythic Kraken Tentacles*.
  * Upgraded fishing rods (e.g., **⚡ GGS Thunder**) completely wipe out junk drops and quadruple Legendary catch rates!

* 🛒 **Interactive Dropdown Market (`discord.ui`)**
  * Modern, UI-driven shop (`!shop` / `!market`) using Discord's native select menus.
  * Instant double-spend protection, user-session guarding, and smooth balance debits.

* 🎒 **Inventory & Trade Economy**
  * Quantity-based item tracking stored persistently in `levels.json`.
  * Liquidate loot back into GG Coins using `!sell <item_id> [quantity|all]`.
  * Send items securely to other players with `!trade @user <quantity> <item_id>`.

* 🛡️ **Server Administration & Auto-Role**
  * Set up automatic role assignment for new server members using `!setjoinrole @role`.
  * Built-in role hierarchy detection and permission checks.

---

## 📋 Command Reference

| Command | Aliases | Description | Example Usage |
| :--- | :--- | :--- | :--- |
| `!fish` | — | Cast your fishing line into the water (45s cooldown). | `!fish` |
| `!shop` | `!market`, `!store` | Open the interactive UI dropdown market to buy gear. | `!shop` |
| `!inventory` | `!inv` | View your backpack, item quantities, and active gear. | `!inventory` |
| `!sell` | `!sel` | Sell items from your inventory for GG Coins. | `!sell bass all` or `!sell shark 2` |
| `!trade` | — | Trade items from your inventory to another user. | `!trade @User 1 thunder` |
| `!setjoinrole` | — | Set the auto-role assigned to new server members. | `!setjoinrole @Member` |

---

## ⚙️ Setup & Installation

### 1. Prerequisites
* **Python 3.10** or higher installed.
* A Discord Bot created via the [Discord Developer Portal](https://discord.com/developers/applications).

> ⚠️ **CRITICAL DISCORD DEVELOPER PORTAL SETTING:**  
> Go to your application in the portal $\rightarrow$ **Bot** tab $\rightarrow$ scroll to **Privileged Gateway Intents** $\rightarrow$ enable **Server Members Intent** and **Message Content Intent**.

### 2. Dependencies Installation
Install the necessary Python dependencies:
```bash
pip install discord.py
