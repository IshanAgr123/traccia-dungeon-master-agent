# AI Dungeon Master & Rules Referee (Traccia Challenge)

## What the Agent Does & Why I Chose It
This project is a two-turn multi-agent adventure set in the **Sunken Watchtower**, built with Google Gemini (`gemini-3.5-flash-lite` via `google-genai`) and instrumented with **Traccia**.

The workflow coordinates four roles across two turns:
- **Dungeon Master (`dm_narrate` & `dm_resolve`):** Narrates the scene, presents hazards, and resolves accepted player actions into the next state.
- **Player Agents (`player_act`):** Two character personas with distinct personalities and inventories (**Lyra**, a cautious ranger, and **Kael**, a reckless duelist).
- **Rules Referee (`referee_check`):** Checks whether a player's chosen `item_used` exists in their inventory before allowing the move. If an item is missing (such as Kael attempting to use `'phoenix_feather'`), the referee rejects the move and triggers a retry with feedback.

I chose this use case because multi-agent turn-taking combined with deterministic rule validation and retries creates clear, multi-step execution traces—making it much easier to inspect handoffs, failures, and step timing than a single-prompt call.

## How I Integrated Traccia
- Initialized Traccia at startup using `init()` so `TRACCIA_API_KEY` from the environment is used to export traces to Traccia.
- Decorated the main orchestration loop (`run_adventure`), DM steps (`dm_narrate`, `dm_resolve`), player actions (`player_act`), referee validation (`referee_check`), and model calls (`call_gemini`) with `@observe()` to capture nested spans and execution flow.
- Kept secrets out of version control by loading keys from `.env` via `python-dotenv`, providing `.env.example` with placeholders, and ignoring `.env` in `.gitignore`.

## How to Run
1. Clone the repository and open the project folder:
   ```bash
   git clone [https://github.com/IshanAgr123/traccia-dungeon-master-agent.git](https://github.com/IshanAgr123/traccia-dungeon-master-agent.git)
   cd traccia-dungeon-master-agent