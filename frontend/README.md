# Finance workspace

From frontend, run npm ci and npm run dev. Open http://localhost:3000.

Set NEXT_PUBLIC_API_URL before building or starting development to override http://127.0.0.1:8000. With the backend and VoiceOS adapter running, upload two CSVs and request a report in VoiceOS. The page polls state every 600 ms after the preceding request finishes.

Set USE_MOCKS=true before starting development or building to enable a standalone sample. Its report button previews fixed fictional results. It does not process uploaded file contents or exercise VoiceOS.

The live CSV comes from the current backend report. The browser does not calculate financial totals.
