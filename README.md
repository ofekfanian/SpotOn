<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.png">
  <img src="docs/assets/logo-light.png" alt="SpotOn logo" width="200">
</picture>

<br>
<br>

# SpotOn

### *Master English, One Word at a Time*

<br>

An elegant English vocabulary companion for Hebrew speakers.
Capture words from real life, practice them in five adaptive game modes,
and talk them through with an AI tutor.

<br>

![Swift](https://img.shields.io/badge/Swift-5.0-F05138?logo=swift&logoColor=white)
![SwiftUI](https://img.shields.io/badge/SwiftUI-Declarative_UI-0071E3?logo=apple&logoColor=white)
![iOS](https://img.shields.io/badge/iOS-17%2B-000000?logo=apple&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Auth_·_Firestore_·_RTDB-FFCA28?logo=firebase&logoColor=black)
![Gemini](https://img.shields.io/badge/Gemini_2.5_Flash-AI_Tutor_·_Vision_·_Enrichment-4285F4?logo=google&logoColor=white)
![Apple Vision](https://img.shields.io/badge/Apple_Vision-On--device_Text_Recognition-000000?logo=apple&logoColor=white)
![SwiftData](https://img.shields.io/badge/SwiftData-Local_Persistence-8E44AD)
![MVVM](https://img.shields.io/badge/Architecture-MVVM-2ECC71)

<br>
<br>

<img src="docs/media/spoton-demo.webp" alt="SpotOn app tour: dashboard, AI enrichment, five practice modes, AI tutor, progress and dark mode" width="860">

<sub><b><a href="docs/media/spoton-demo.mp4">▶ Watch the full tour with sound (59s, 1080p)</a></b> · <b><a href="docs/media/spoton-demo-he.mp4">▶ צפו בגרסה העברית</a></b> · made with <a href="https://github.com/heygen-com/hyperframes">HyperFrames</a>, source in <a href="video/"><code>video/</code></a></sub>

</div>

<br>

---

## Overview

You hear a new English word in a meeting, a series, or on the street.
**SpotOn turns that moment into lasting vocabulary.** Save the word with its
context, let AI enrich it with a definition, translation and real usage
examples, then lock it in through fast, beautiful practice games that adapt
to your level as you improve. Fully bilingual, English and Hebrew.

<br>

## Screenshots

<table align="center">
  <tr>
    <td align="center"><img src="docs/screenshots/home.png" width="190" alt="Home dashboard"><br><sub><b>Dashboard</b></sub></td>
    <td align="center"><img src="docs/screenshots/daily-quiz.png" width="190" alt="Daily quiz"><br><sub><b>Daily Quiz</b></sub></td>
    <td align="center"><img src="docs/screenshots/word-detail.png" width="190" alt="AI-enriched word"><br><sub><b>AI Enrichment</b></sub></td>
    <td align="center"><img src="docs/screenshots/add-word.png" width="190" alt="Add a word"><br><sub><b>Add Words</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/learn.png" width="190" alt="Learn hub"><br><sub><b>Learn Hub</b></sub></td>
    <td align="center"><img src="docs/screenshots/flashcards.png" width="190" alt="Flashcards"><br><sub><b>Flashcards</b></sub></td>
    <td align="center"><img src="docs/screenshots/blitz.png" width="190" alt="60 second blitz"><br><sub><b>60 Second Blitz</b></sub></td>
    <td align="center"><img src="docs/screenshots/reading.png" width="190" alt="Reading pathways"><br><sub><b>Reading Pathways</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/sentences.png" width="190" alt="Sentence completion"><br><sub><b>Sentences</b></sub></td>
    <td align="center"><img src="docs/screenshots/tutor.png" width="190" alt="AI English tutor"><br><sub><b>AI Tutor</b></sub></td>
    <td align="center"><img src="docs/screenshots/progress.png" width="190" alt="Weekly progress"><br><sub><b>Progress</b></sub></td>
    <td align="center"><img src="docs/screenshots/home-dark.png" width="190" alt="Dark mode"><br><sub><b>Dark Mode</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/scan-text.png" width="190" alt="Scan Text with Apple Vision"><br><sub><b>Scan Text</b></sub></td>
  </tr>
</table>

<br>

## Features

| Feature | Description |
|---|---|
| **Adaptive Levels** | A placement test sets your starting level; the app promotes you automatically as XP grows, with an animated Level Up banner. No manual level picking, ever |
| **Personal Word Bank** | Save words with context, tags, level and Hebrew translation. Synced to the cloud, searchable, paginated |
| **AI Enrichment** | Every saved word is automatically enriched by Gemini: definition, Hebrew translation, part of speech, and business, casual and tech example sentences |
| **Smart Flashcards** | Decks built strictly at your level with zero repeats across sessions. Words you miss are added to your bank and flagged for review automatically |
| **Reading Pathways** | Leveled passages where every single word is tappable: a glass popup shows instant translation, an AI completed definition, and one-tap save |
| **60 Second Blitz** | Race the clock. Swipe and tap through your words before time runs out |
| **Sentence Completion** | Fill in the blank at your level, then see the full Hebrew translation |
| **Snap and Learn** | Point your camera at anything and Gemini Vision names it in English and Hebrew |
| **Scan Text** | Photograph a page, a sign or a menu: Apple Vision reads the English text on the device, and you pick which words go into your bank |
| **AI English Tutor** | Chat or hold a live voice call with a Gemini powered tutor that gently corrects your mistakes |
| **Idiom of the Day** | 45 curated idioms rotating every 24 hours, with example and Hebrew translation toggles |
| **Sign in with Google** | One tap authentication alongside classic email and password |
| **Friends and Leaderboard** | Invite friends with a six character code and compete on XP, streaks and word counts |
| **Feedback Sounds** | Subtle system sounds for correct and wrong answers in every quiz mode |
| **Full Dark Mode** | The entire Crystal design system adapts, including the app icon and splash screen |
| **Home Screen Widget** | Idiom of the Day, straight on your home screen |

<br>

## Progression and XP

One XP economy feeds an automatic level system, synced live via Firebase
Realtime Database with an animated counter.

| Action | Reward |
|---|:---:|
| Add a word, manually or with the camera | +10 XP |
| Blitz, per correct answer | +5 XP |
| Sentence Completion, per correct answer | +5 XP |
| Reading quiz, per correct answer, first completion | +5 XP |
| Flashcards, per known word | +2 XP |
| Daily practice | Streak +1 |

| Level | Reached at |
|---|:---:|
| Beginner | placement test |
| Intermediate | 600 XP |
| Advanced | 1,800 XP |

<br>

## Architecture

Clean **MVVM** with SwiftUI, structured concurrency with async await, and a
strict service layer.

```
SpotOn/
├── Models/          Word · ReadingPassage · UserProfile · Idiom · ChatMessage
├── ViewModels/      Auth (+ LevelSystem) · WordBank · Blitz · Chat · VoiceCall
├── Views/           Dashboard · WordBank · Learn Hub · Reading · Settings
├── Services/        Firestore · RealtimeDatabase · LLMEnrichment · GeminiVision · AppleVision
│                    Speech · SpeechRecognizer · Sound · Friends · Notifications
├── Extensions/      CrystalTheme (design system) · helpers
└── Resources/       vocabulary.json · idioms.json · passages.json · sentences.json
```

**Data layer**

| Store | Role |
|---|---|
| Firestore | Word bank, user profiles, friends |
| Realtime Database | XP and streaks, with atomic server side increments |
| SwiftData | Reading passages and per word progress, seeded on first launch |
| Bundled JSON | 671 leveled vocabulary words, 45 idioms, sentence drills, passages |
| Gemini 2.5 Flash | Tutor chat, voice call replies, image recognition, word enrichment |

<br>

## Getting Started

**Requirements:** Xcode 16 or newer, iOS 17 or newer

```bash
git clone https://github.com/ofekfanian/SpotOn.git
cd SpotOn
```

**Step 1 · Gemini API key**

```bash
cp SpotOn/Config/APIKeys.example.xcconfig SpotOn/Config/APIKeys.xcconfig
```

Paste your key from [Google AI Studio](https://aistudio.google.com/apikey) into
`APIKeys.xcconfig`. The file is gitignored, so your key never leaves your machine.

**Step 2 · Firebase**

Add your own `GoogleService-Info.plist` from the
[Firebase console](https://console.firebase.google.com) to the `SpotOn/` folder,
with Auth (Email and Password), Firestore and Realtime Database enabled.
To activate the Google sign-in button, also enable the Google provider and add
your `REVERSED_CLIENT_ID` as a URL scheme in `Info.plist`.

**Step 3 · Run**

Open `SpotOn.xcodeproj`, select the **SpotOn** scheme, and press **⌘R**.

<br>

## The Crystal Design System

A single design language across every screen, defined in
[`CrystalTheme.swift`](SpotOn/Extensions/CrystalTheme.swift).

| Element | Detail |
|---|---|
| Crystal palette | crystalBlue, crystalMint and crystalGold gradients |
| Glassmorphism | Ultra thin material cards with gradient stroke borders |
| Scattered letters | A subtle alphabet backdrop on every screen |
| Adaptive | Every component ships with light and dark variants |

<br>

---

<div align="center">

<sub>Built with SwiftUI and Firebase · iOS course final project</sub>

<sub>© 2026 SpotOn · Ofek Fanian</sub>

</div>
