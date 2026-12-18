# AI-UGC

An end-to-end workflow for creating short, realistic AI UGC (user-generated content) videos. The project combines a real reference ad, synthetic avatar generation, voiceover production, app screen recording, and final editing for a polished 15-second video.

## References

- **Project inspiration:** [How to Make Realistic AI UGC Ads](https://www.youtube.com/watch?v=kvf2lRSGixg&t=433s)
- **Project backlog:** [AI-UGC Path A Hub - Notion Kanban Board](https://app.notion.com/p/AI-UGC-Path-A-Hub-4380fdbde9e581ac83e0c4918143b4ff?source=copy_link)

Backlog items, priorities, and progress are managed through the Notion Kanban board.

## Current Production Workflow

The current workflow is organized into three tracks that come together in the final 15-second practice video.

```mermaid
flowchart TD
    TRACK1["<b>Track 1: AI Avatar (Step 2)</b>"]
    TRACK2["<b>Track 2: Full 15s Voiceover (Free Tier)</b>"]
    TRACK3["<b>Track 3: Real App Screen Recording</b>"]

    REF["Reference Still (1:13.jpg)"]
    BANANA["Nano Banana Pro (One-Shot Prompt)"]
    STILL["Synthetic AI Avatar Still"]
    TALK["Kling Lip-Sync / VidLab / HeyGen"]
    HOOK["4s AI Talking-Head Hook Clip"]

    SCRIPT["42-Word Storyboard Script"]
    SPEED["Minimalist Speech / ElevenLabs"]
    FULL["Full 15s Audio File"]
    HOOK_AUDIO["0:00-0:04 Hook Audio"]
    BODY_AUDIO["0:04-0:15 Body Audio"]

    RECORD["Kanscut App (125-150% Zoom)"]
    RAW["Record 15-20s Raw Footage"]
    UI["UI Beats: Agent -> Kanscut Drag -> Analytics"]
    SCREEN["App Screen Recording"]

    CUT["CapCut (9:16 Canvas)"]
    EDIT["Hard Cut at 0:04 + Trim Dead Air"]
    SPEED_CAP["Speed Up to 11s + Speed UI to 1s"]
    NATIVE["Native Captions"]
    OUTPUT["Practice Video #1 (15s 9:16 MP4)"]

    TRACK1 --> REF
    REF --> BANANA
    BANANA --> STILL
    STILL --> TALK
    TALK --> HOOK

    TRACK2 --> SCRIPT
    SCRIPT --> SPEED
    SPEED --> FULL
    FULL --> HOOK_AUDIO
    FULL --> BODY_AUDIO

    TRACK3 --> RECORD
    RECORD --> RAW
    RAW --> UI
    UI --> SCREEN

    HOOK --> CUT
    HOOK_AUDIO --> CUT
    BODY_AUDIO --> CUT
    SCREEN --> CUT

    CUT --> EDIT
    EDIT --> SPEED_CAP
    SPEED_CAP --> NATIVE
    NATIVE --> OUTPUT
```

### Track 1 - AI Avatar

1. Start with a real reference still captured from a successful UGC ad.
2. Generate a synthetic avatar with Nano Banana Pro using a one-shot prompt.
3. Create the avatar still, then prepare a lip-synced talking-head clip with King Lip Sync, VidLab, or HeyGen.
4. Use the result as the AI hook clip at approximately 4 seconds.

The reference should preserve natural details such as skin texture, lighting, clothing, and background imperfections. When creating an avatar, make the character clearly synthetic and avoid copying or impersonating a real person.

### Track 2 - Full 15-Second Voiceover

1. Write a 42-word storyboard script.
2. Keep the script natural and concise, with a fast, elevated speaking style.
3. Generate:
   - A 0-4 second hook audio file
   - A 4-15 second body audio file
   - A final full-length 15-second voiceover
4. Use the hook and body sections as separate inputs for their corresponding video sections.

### Track 3 - Real App Screen Recording

1. Record the app at approximately 125-150% zoom in Kanscut.
2. Capture approximately 15-20 seconds of raw footage.
3. Drag the relevant UI actions into a simple sequence.
4. Feed the finished screen sequence into the final edit.

Useful screen recording elements include:

- Opening the app
- Interacting with the primary UI
- Dragging or dropping a relevant asset
- Showing the agent or analytics result

## Final Edit

The three tracks are assembled in CapCut using a 9:16 canvas:

1. Cut and merge the lip-sync, voiceover, and app footage.
2. Trim at 0:04 for the hook transition.
3. Remove dead air and tighten transitions.
4. Add speed-up, native-style captions, and cutaways where needed.
5. Export the result as a 15-second MP4.

Typical final edit settings:

| Element | Target |
| --- | --- |
| Format | 9:16 vertical video |
| Length | Approximately 15 seconds |
| Hook | 0-4 seconds |
| Body | 4-15 seconds |
| Cut style | Hard cuts, minimal dead air |
| Captions | Native-style and easy to read |

## Repository Structure

- `practice-video-1/` - Assets and output from the first practice production.
- `swipe-folder/` - Reference ads, still frames, and source video material.
- `AGC-vid-res/` - Additional video resources.

## Working Process

1. Pick a reference ad and place its still or video in `swipe-folder/`.
2. Create or collect backlog tasks on the [Notion Kanban board](https://app.notion.com/p/AI-UGC-Path-A-Hub-4380fdbde9e581ac83e0c4918143b4ff?source=copy_link).
3. Produce the avatar and voice tracks.
4. Record and prepare the app sequence.
5. Assemble the final video in CapCut.
6. Export and review the first 15-second practice cut.