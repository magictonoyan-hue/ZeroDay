"""Real CR upgrade shop affecting RoomScene visuals (monitors, cat pet, lamp, hoodie outfit)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShopItem:
    id: str
    title: str
    cost_cr: int
    desc: str


ITEMS: list[ShopItem] = [
    ShopItem("dual_monitor", "Dual Monitor", 150, "2nd screen on your desk in RoomScene"),
    ShopItem("triple_monitor", "Triple Monitor", 400, "3-screen Command Center setup"),
    ShopItem("neon_cat", "Cyber Cat Pet", 200, "Animated neon cat walking in your room!"),
    ShopItem("synth_lamp", "Warm Synth Lamp", 120, "Adds cozy ambient neon glow to RoomScene"),
    ShopItem("hoodie_cyan", "Cyan Hoodie", 100, "Custom cyan rim-lit character outfit"),
    ShopItem("hoodie_amber", "Amber Hoodie", 100, "Custom amber rim-lit character outfit"),
    ShopItem("hoodie_purple", "Purple Hoodie", 100, "Custom violet rim-lit character outfit"),
]
BY_ID = {i.id: i for i in ITEMS}


def get_owned_items(db) -> set[str]:
    raw = db.get_setting("shop_owned", "") or ""
    return {x for x in raw.split(",") if x}


def buy_item(db, item_id: str) -> tuple[bool, str]:
    item = BY_ID.get(item_id.strip().lower())
    if not item:
        return False, f"Unknown item '{item_id}'. Run 'shop' to list."
    owned = get_owned_items(db)
    if item.id in owned:
        return False, f"Already owned: {item.title}"
    rs = db.get_room_state()
    cr = int(rs.get("credits", 0))
    if cr < item.cost_cr:
        return False, f"Need {item.cost_cr} CR (you have {cr} CR)."
    db.set_credits(cr - item.cost_cr)
    owned.add(item.id)
    db.set_setting("shop_owned", ",".join(sorted(owned)))
    if item.id.startswith("hoodie_"):
        db.set_setting("outfit", item.id.split("_", 1)[1])
    return True, f"Purchased {item.title} for {item.cost_cr} CR!"


def format_shop_report(db) -> list[str]:
    owned = get_owned_items(db)
    cr = int(db.get_room_state().get("credits", 0))
    lines = [f"=== ATX-SHOP (Balance: {cr} CR) ==="]
    for it in ITEMS:
        tag = "[OWNED]" if it.id in owned else f"{it.cost_cr:3d} CR "
        lines.append(f"  {tag}  {it.id:<15s} — {it.desc[:36]}")
    lines.append("Buy: buy <id>   |   Outfit: outfit green|cyan|amber|purple")
    return lines
