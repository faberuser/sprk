# sprk

## Disclaimer

This project is for educational and preservation purposes only.

- All trademarks, copyrights, and other intellectual property related to the original game and its associated franchise belong to their respective owners.
- This repository does not include any copyrighted game assets, binaries, or master data.
- Use this software at your own risk. The authors assume no responsibility for any damages or legal consequences resulting from its use.

## Implemented / Testing

The following server flows are implemented.

- **Account basics:** guest authentication, login/logout, in-memory sessions, and account state restored at login.
- **Campaign basics:** battle entry/completion, table-based rewards and EXP, dungeon visits, and scenario completion.
- **Stamina:** balance tracking, regeneration, purchases, and consumption.
- **Tutorial:** rewards, hero recruitment, scripted battle progress, and reconnect support.
- **Hero collection:** Hero's Inn recruitment, ruby purchases, hero selectors, multiple-hero selectors, and growth tickets.
- **Hero management:** skill learning/upgrades/extensions, awakening trials and purification, transcendence and standard skill pages, limit breaks, bookmarks, avatars, and account-wide equipment/skill presets.
- **Costumes:** normal body-costume purchases and selectors, ownership, equip/unequip, appearance presets, unique-weapon visibility, and gold/EXP bonuses.
- **Item shops:** table-defined listings and prices, supported currencies, NPC discounts, rotating stock/restocking, and persistent purchase limits.
- **Equipment:** equip/unequip and swapping, material-based upgrades/awakening, tier changes, option upgrades/rerolls, skill rerolls, enchanting/confirmation, dismantling, and artifact restoration.
- **Soul weapons:** liberation, grade upgrades, ether injection/reinforcement, option renewal/confirmation, transitions, dismantling, and configurable soul-stone restoration with mileage rewards.
- **Runes and loadouts:** hero rune pages, equip/removal with paid preservation, equipment loadout slots, punishment-rune crafting/storage/expansion, and equipment-rune dismantling.
- **Additional progression and customization:** NPC gifts/reward claims, class-buff spending/reset with configurable local point earnings, team-buff upgrades, hair/weapon unlocks from costumes, accessory selectors/positioning, and customization resets.
- **Specialized items:** EXP flask filling/cancellation, pet/accessory selectors, nickname/guild-name tickets, awakening/soul transition tickets, soul growth tickets, transcendence-point potions, and extra-option equipment selectors.
- **Valance equipment:** crafting, identification, awakening, enchanting, and persistent confirmation choices.
- **Inventory:** supported consumables, boxes/selectors, locks, selling/dismantling, equipment storage/expansion, and timed gold/EXP boosters.
- **Crafting:** recipes, slots, timed completion/cancellation, and collection.
- **Mail:** personal/global inboxes, pagination, expiry, and atomic attachment claims.
- **Friends:** search, invitations, acceptance/removal, daily points, and live notifications.
- **Chat:** native TCP world/channel messages, whispers, guild messages, and reconnect history.
- **Attendance and login rewards:** configurable daily/conditional calendars, accumulated-login milestones, UTC resets, and persistent claims.
- **Achievements and quests:** extracted achievement/subquest definitions, progress from supported gameplay, reward claims, and login/gameplay notifications.
- **Completion rewards:** chapter-star rewards, entitlement-checked clear/newcomer missions, and claims for persisted world-map events.
- **Development tools:** GM/cheat commands for currencies, heroes, levels, unlocks, and equipment.

Equipment-extension configuration and data limitations are documented in [hero-equipment-extensions.md](docs/hero-equipment-extensions.md).

## WIP / Future Implementation

This backlog includes partial implementations and systems not started yet; it is not a priority order. An empty success response from the generic fallback does not count as an implemented feature.

### Accounts, quests, and rewards

- **Account services:** account linking/recovery, nickname/country changes, player inspection/search, remaining native account queries, and token expiry/refresh validation (`user/*`).
- **Progression data and dependencies:** restore actual main-quest definitions (the extracted table contains only a placeholder), original attendance schedules, and world-map event generation/completion rules. Add achievement/mission tracking for future battle modes, collection archives, NPC gifts, and equipment/soul-weapon progression. Connect paid mission entitlements to verified purchases (`quest/*`, `world_map/*`, `clear_mission/*`, `newbie_mission/*`).
- **Seasonal progression and rewards:** King's Pass, monthly hero completion, phase-step rewards, scheduled push rewards, and coupon redemption (`kings_pass/*`, `monthly_hero/*`, `phase_step/*`, `push_reward/*`, `promotion/*`).

### Hero, equipment, and item extensions

- **Missing original rules:** soul-weapon limit-break definitions and recipe-consumable recipes. Handlers accept configured definitions, but these features remain disabled without them. Class-buff point earnings and soul-stone restoration use explicitly local rules; original server balance is not reproduced.
- Normal body costumes, hair/weapon customization, and accessories are implemented separately.
- **Unavailable shop stock:** all extracted accessory shop rows have `IsOpen=false`; the purchase handler enforces those flags. Accessory selectors still work. Hair/weapon pieces in this extraction are unlocked through costumes rather than separate paid listings.
- **Battle and event dependencies:** event flasks, archive/achievement potions, mode-specific recovery items, and boosters whose battle modes/reward calculations are unfinished remain unsupported. EXP flasks currently use the campaign's existing all-hero EXP handling for capped heroes. Pet selectors persist collection ownership; the broader pet system remains below.
- **Valance tier upgrades:** the extracted request has no target/material fields and no matching upgrade rules; it returns a failure without spending items. Other Valance flows are implemented.

### Dungeons, raids, and multiplayer

- **Campaign completion:** stricter battle-result validation, participating-hero reward handling, selected rewards, dungeon resets, sweeps, and dispatch missions (`campaign/*`, `sweep/*`, `dispatch/*`).
- **Dungeon-specific progression:** tower and maze rewards/resets, day-of-week and underground-prison state/keys, treasure-house runs, and God King trials (`campaign/*tower*`, `maze_tower/*`, `dow_dungeon/*`, `under_prison/*`, `treasure_house/*`, `godking_trial/*`).
- **Special battle modes:** Eclipse decks/runs/results, Ordeal Arena nodes/buffs/resurrection, punishment raids, and Shakmeh passive state (`eclipse/*`, `ordeal_arena/*`, `punishment_raid/*`, `shakmeh_dungeon/*`).
- **Co-op rooms and raids:** room creation/search/join/leave, host transfer, readiness/polling, shared battle state, raid resets, and multiplayer reward claims (`party_dungeon/*`, `raid/*`, `campaign/*multiplay*`).
- **World and challenge bosses:** boss HP, scores, rankings, daily/seasonal rewards, and challenge-raid leaderboards (`world_boss/*`, `event_world_boss/*`, `raid/*challenge_raid*`).

### Arena and guilds

- **PvP arena:** matchmaking/cancellation, battle results, offline matches, ranks, seasons, and global leaderboards (`match/*`, `global_arena/*`).
- **Guild progression:** contributions, attendance/rewards, guild levels/skills, buildings/investment, and guild currencies/shops (`guild/*`, `shop/*`).
- **Guild battle modes:** raid sessions/loot/rankings, guild arena registration/decks/matches, conquest/suppression sessions/scores, and ranking boards (`guild_raid/*`, `guild_arena/*`, `guild_suppress/*`, `guild_ranking_board/*`).

### Shops, events, and pets

- **Advanced shops and billing:** event/guild currencies, selection shops, dynamic offers/discounts, paid dungeon access, paid bundles, and platform purchase verification. The extracted paid-product identifiers do not include the original live server's full prices/reward catalog (`shop/*`, `cashshop/*`, `payment/*`).
- **Equipment summons:** free/paid equipment gacha, pickup groups, mileage/pity, and ceiling rewards (`equip_gacha/*`).
- **Events:** calendars, event-step progress/rewards, equipment forging/exchange, event crafting, and roulette rewards (`event/*`, `event_step/*`, `event_equip/*`, `item/event_craft_item`, `item/reward_event_roulette`).
- **Pets:** collection/gacha, eggs/incubators, feeding/interactions, awakening/tier upgrades, house layouts, and exploration missions (`pet/*`).

## Building the Server

### Prerequisites

- Rust 1.9+ ([Install from https://rustup.rs](https://rust-lang.org/tools/install/))
- SQLite ([bundled with the project](https://www.sqlite.org/download.html))

### Build Steps

```bash
# Navigate to the server directory
cd server

# Build in release mode
cargo build --release

# The binary will be at target/release/sprk-server.exe (Windows)
# Or target/release/sprk-server (Linux/Mac)
```

### Running the Server

```bash
# Run the server (default port 8080)
cargo run --release

# Or run the binary directly
./target/release/sprk-server
```

The server will:

1. Create a SQLite database file (`sprk.db`) on first run
2. Initialize all required tables
3. Start listening on `http://0.0.0.0:8080`
