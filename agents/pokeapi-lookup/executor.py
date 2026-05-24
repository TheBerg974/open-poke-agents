"""
pokeapi-lookup/executor.py
──────────────────────────
APM sub-agent that fetches live Pokemon data from the official PokeAPI
(https://pokeapi.co) — free, no authentication required.

Supports four info modes:
  overview   — types, abilities, and a compact base-stat summary
  stats      — full base stats with visual bar representation
  moves      — first 20 learnable moves with level/method
  evolution  — complete evolution chain with trigger details

This is a fully functional agent (not a stub): it makes real HTTP calls
and returns structured, human-readable results.
"""

from __future__ import annotations

from typing import Any

import httpx

BASE = "https://pokeapi.co/api/v2"
TIMEOUT = 15.0


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

async def _get(client: httpx.AsyncClient, url: str) -> dict[str, Any]:
    resp = await client.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _bar(value: int, max_val: int = 255, width: int = 20) -> str:
    filled = round(value / max_val * width)
    return "█" * filled + "░" * (width - filled)


def _title(s: str) -> str:
    return s.replace("-", " ").title()


# ──────────────────────────────────────────────────────────────────────────────
# Info modes
# ──────────────────────────────────────────────────────────────────────────────

async def _overview(pokemon_data: dict) -> str:
    name = _title(pokemon_data["name"])
    dex_id = pokemon_data["id"]
    types = " / ".join(_title(t["type"]["name"]) for t in pokemon_data["types"])
    abilities = ", ".join(
        _title(a["ability"]["name"]) + (" (hidden)" if a["is_hidden"] else "")
        for a in pokemon_data["abilities"]
    )
    height_m = pokemon_data["height"] / 10
    weight_kg = pokemon_data["weight"] / 10

    stats = {s["stat"]["name"]: s["base_stat"] for s in pokemon_data["stats"]}
    total = sum(stats.values())

    lines = [
        f"#{dex_id:03d} {name}",
        f"Type      : {types}",
        f"Abilities : {abilities}",
        f"Height    : {height_m} m    Weight: {weight_kg} kg",
        "",
        "Base Stats (total: {})".format(total),
        f"  HP      : {stats.get('hp', '?'):>3}",
        f"  Attack  : {stats.get('attack', '?'):>3}",
        f"  Defense : {stats.get('defense', '?'):>3}",
        f"  Sp. Atk : {stats.get('special-attack', '?'):>3}",
        f"  Sp. Def : {stats.get('special-defense', '?'):>3}",
        f"  Speed   : {stats.get('speed', '?'):>3}",
    ]
    return "\n".join(lines)


async def _stats(pokemon_data: dict) -> str:
    name = _title(pokemon_data["name"])
    lines = [f"Base stats for {name}:", ""]
    for s in pokemon_data["stats"]:
        val = s["base_stat"]
        stat_name = _title(s["stat"]["name"])
        lines.append(f"  {stat_name:<16} {val:>3}  {_bar(val)}")
    total = sum(s["base_stat"] for s in pokemon_data["stats"])
    lines += ["", f"  {'TOTAL':<16} {total:>3}"]
    return "\n".join(lines)


async def _moves(pokemon_data: dict) -> str:
    name = _title(pokemon_data["name"])
    move_entries = pokemon_data.get("moves", [])

    # Sort by level-up moves first, then others; take first 20
    def sort_key(entry):
        for detail in entry["version_group_details"]:
            if detail["move_learn_method"]["name"] == "level-up":
                return (0, detail["level_learned_at"])
        return (1, 0)

    sorted_moves = sorted(move_entries, key=sort_key)[:20]
    lines = [f"Moves for {name} (up to 20):", ""]

    for entry in sorted_moves:
        move_name = _title(entry["move"]["name"])
        # Find any level-up detail
        level_detail = next(
            (d for d in entry["version_group_details"]
             if d["move_learn_method"]["name"] == "level-up"),
            None,
        )
        if level_detail:
            lines.append(f"  Lv {level_detail['level_learned_at']:>3}  {move_name}")
        else:
            method = _title(
                entry["version_group_details"][0]["move_learn_method"]["name"]
            ) if entry["version_group_details"] else "Unknown"
            lines.append(f"  ({method:<10})  {move_name}")

    return "\n".join(lines)


async def _evolution(client: httpx.AsyncClient, pokemon_data: dict) -> str:
    species_url = pokemon_data["species"]["url"]
    species = await _get(client, species_url)
    evo_chain_url = species["evolution_chain"]["url"]
    evo_chain = await _get(client, evo_chain_url)

    lines: list[str] = ["Evolution chain:", ""]

    def walk(node: dict, depth: int = 0) -> None:
        indent = "  " * depth
        species_name = _title(node["species"]["name"])
        if node["evolution_details"]:
            detail = node["evolution_details"][0]
            trigger = _title(detail.get("trigger", {}).get("name", ""))
            extras = []
            if detail.get("min_level"):
                extras.append(f"Lv {detail['min_level']}")
            if detail.get("item"):
                extras.append(_title(detail["item"]["name"]))
            if detail.get("held_item"):
                extras.append(f"holding {_title(detail['held_item']['name'])}")
            if detail.get("time_of_day"):
                extras.append(detail["time_of_day"])
            extra_str = " (" + ", ".join(extras) + ")" if extras else ""
            lines.append(f"{indent}→ {species_name}  [{trigger}{extra_str}]")
        else:
            lines.append(f"{indent}{species_name}")
        for child in node.get("evolves_to", []):
            walk(child, depth + 1)

    walk(evo_chain["chain"])
    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────────────────────
# Public entry point
# ──────────────────────────────────────────────────────────────────────────────

async def execute(tool_input: dict) -> dict:
    pokemon = str(tool_input.get("pokemon", "")).strip().lower()
    info = str(tool_input.get("info", "overview")).strip().lower()

    if not pokemon:
        return {"error": "Missing required parameter: pokemon"}

    async with httpx.AsyncClient() as client:
        try:
            pokemon_data = await _get(client, f"{BASE}/pokemon/{pokemon}")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return {"error": f"Pokemon '{pokemon}' not found. Check the spelling or try the Pokedex number."}
            return {"error": f"PokeAPI error {exc.response.status_code}: {exc.response.text[:200]}"}
        except httpx.RequestError as exc:
            return {"error": f"Network error reaching PokeAPI: {exc}"}

        if info == "stats":
            result = await _stats(pokemon_data)
        elif info == "moves":
            result = await _moves(pokemon_data)
        elif info == "evolution":
            result = await _evolution(client, pokemon_data)
        else:
            result = await _overview(pokemon_data)

    return {"result": result, "pokemon": _title(pokemon_data["name"]), "info": info}
