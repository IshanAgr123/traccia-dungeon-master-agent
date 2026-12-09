import json
import os
from typing import Any
from dotenv import load_dotenv
from google import genai
from traccia import init, observe

load_dotenv()
init()

client = genai.Client(api_key=os.getenv("GEMINI API KEY"))
MODEL = "gemini-3.5-flash-lite"

PLAYERS: dict[str, dict[str, Any]] = {
    "Lyra": {
        "archetype": "Cautious Ranger",
        "personality": "Observant, pragmatic, prefers scouting and safe routes.",
        "inventory": ["healing_potion", "rope", "torch"],
    },
    "Kael": {
        "archetype": "Reckless Duelist",
        "personality": "Bold, impatient, charges ahead and boasts.",
        "inventory": ["iron_dagger", "torch"],
    },
}


@observe()
def call_gemini(system_prompt: str, user_prompt: str) -> str:
    response = client.models.generate_content(
        model=MODEL,
        contents=f"System instructions:\n{system_prompt}\n\nTask:\n{user_prompt}",
    )
    return (response.text or "").strip()


@observe()
def dm_narrate(scene_state: dict[str, Any], turn: int) -> str:
    system = "You are a concise Dungeon Master running a short 2-turn adventure. Keep narration under 3 sentences."
    prompt = f"Turn {turn}. Current state: {json.dumps(scene_state)}. Describe the scene and ask the players what they do."
    return call_gemini(system, prompt)


@observe()
def player_act(player_name: str, scene_text: str, feedback: str | None = None) -> dict[str, str]:
    info = PLAYERS[player_name]
    retry_note = f"\nReferee rejection feedback to fix: {feedback}" if feedback else ""

    # On Turn 1, nudge Kael to test an unowned item once so we get a clear rule rejection in the trace
    test_hint = (
        "\nFor this first attempt, try using 'phoenix_feather' so we can test inventory rule enforcement."
        if (player_name == "Kael" and not feedback)
        else ""
    )

    system = (
        f"You are {player_name}, a {info['archetype']}. Personality: {info['personality']}. "
        f"Allowed inventory items: {info['inventory']}. "
        "Respond ONLY with valid JSON containing keys 'action' (short string) and 'item_used' (string or null)."
    )
    prompt = f"Scene: {scene_text}{retry_note}{test_hint}"
    raw = call_gemini(system, prompt)

    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        parsed = json.loads(cleaned)
        return {
            "action": str(parsed.get("action", "Look around carefully.")),
            "item_used": parsed.get("item_used"),
        }
    except Exception:
        return {"action": cleaned[:200], "item_used": None}


@observe()
def referee_check(player_name: str, move: dict[str, str]) -> dict[str, Any]:
    inventory = PLAYERS[player_name]["inventory"]
    item = move.get("item_used")

    if item and item != "null" and item not in inventory:
        return {
            "allowed": False,
            "reason": f"{player_name} does not have '{item}' in inventory ({inventory}).",
        }

    return {"allowed": True, "reason": "Move is valid under inventory rules."}


@observe()
def dm_resolve(turn: int, narration: str, accepted_moves: list[dict[str, Any]]) -> str:
    system = "You are a concise Dungeon Master. Summarize what happens next in 2-3 sentences based only on legal moves."
    prompt = f"Turn {turn}\nNarration: {narration}\nAccepted moves: {json.dumps(accepted_moves)}"
    return call_gemini(system, prompt)


@observe()
def run_adventure() -> str:
    state = {
        "location": "Sunken Watchtower",
        "hazard": "A locked iron gate blocks the stairs while shadows stir below.",
        "players": {k: v["inventory"] for k, v in PLAYERS.items()},
    }
    transcript: list[str] = []

    for turn in range(1, 3):
        narration = dm_narrate(state, turn)
        transcript.append(f"--- Turn {turn} ---\nDM: {narration}")
        accepted_moves: list[dict[str, Any]] = []

        for player_name in PLAYERS:
            move = player_act(player_name, narration)
            verdict = referee_check(player_name, move)

            if not verdict["allowed"]:
                transcript.append(
                    f"Referee REJECTED {player_name}'s move ({move}): {verdict['reason']}"
                )
                move = player_act(player_name, narration, feedback=verdict["reason"])
                verdict = referee_check(player_name, move)

            if verdict["allowed"]:
                accepted_moves.append({"player": player_name, **move})
                transcript.append(f"{player_name} acts: {move}")
            else:
                fallback = {"action": "Holds position and watches the room.", "item_used": None}
                accepted_moves.append({"player": player_name, **fallback})
                transcript.append(f"{player_name} falls back: {fallback}")

        resolution = dm_resolve(turn, narration, accepted_moves)
        transcript.append(f"DM Resolution: {resolution}")
        state["last_resolution"] = resolution

    return "\n".join(transcript)


if __name__ == "__main__":
    print(run_adventure())