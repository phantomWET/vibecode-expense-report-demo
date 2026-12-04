# VoiceOS tool adapter

Run `npm ci` in this folder. In VoiceOS, open **Apps → Custom → Create**, then enter `node /absolute/path/to/voiceos/server.js` as a launch command. Use the actual path on your Mac. Where the app exposes **Install from folder**, it also accepts the manifest in this folder. VoiceOS must be able to launch Node.js.

Start the finance backend on 127.0.0.1:8000 and upload the sample CSVs in the browser. Ask which expense registers are loaded. Then ask for the approved November 2026 expenses grouped by department and category.

The adapter sends reporting instructions to the local finance backend and returns counts to VoiceOS. The report itself and its download are in the browser.
