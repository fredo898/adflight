# Amazon Sponsored Ads Creative Best Practices & AdFlight AI Construction Logic

This guide documents Amazon Ads' official technical specifications, moderation guardrails, and creative best practices across **Sponsored Brands (SB)**, **Sponsored Display (SD)**, **Sponsored Brands Video (SBV)**, and the **Sponsored Products Multi-Video ("One Feature per Video") update** — and explains how AdFlight's 5-stage AI pipeline translates those rules into higher-converting, first-pass-approved creatives.

---

## Part 1 — Official Amazon Ads Specifications & Best Practices

### 1. Sponsored Brands (SB — Product Collection & Store Spotlight)

| Component | Technical Specification | Hard Moderation Rules (Rejection Triggers) | High-ROAS Best Practices |
| :--- | :--- | :--- | :--- |
| **Headline** | Max **50 characters** (`25` chars in JP) | No ALL CAPS, no excessive punctuation (`!!!`), no unsubstantiated superlatives (`"Best Seller"`, `"#1"`, `"Cheapest"`), no time-sensitive urgency (`"Sale ends today"`). Zero spelling/grammar errors. | Front-load the core benefit or differentiator in the first 3–4 words; pair emotional benefit with verifiable proof (`"100% Recycled"`, `"Waterproof"`). |
| **Custom Image** | Min **1200 × 628 px** (`1.91:1`), JPEG/PNG, max **5 MB**, sRGB | **ZERO embedded text, graphics, badges, logos, borders, watermarks, or collages.** No blurry images. No Amazon trademarks/buttons. Avoid readable background packaging text that looks like an overlay. | Show a **single hero product in realistic lifestyle context** (in-use scene vs. plain white cutout). Use strong foreground/background contrast for mobile legibility. |
| **Brand Logo** | Min **400 × 400 px** (`1:1`), max **1 MB**, PNG/JPG | Must be the real brand logo matching product packaging on white or transparent background. Never upload an ASIN product photo or lifestyle crop as the logo. | Keep generous padding inside the 1:1 square so circular/rounded Amazon placements do not clip lettermarks. |

---

### 2. Sponsored Display (SD — Custom Image & Video / Responsive eCommerce)

Sponsored Display natively injects live Amazon e-commerce elements (**price, Prime badge, star ratings, deals, and CTA buttons**) around your asset. Designing *against* those native UI layers is the #1 mistake agencies make.

#### Sponsored Display Custom Image
- **Dimensions & Format:** Min **1200 × 628 px** (`1.91:1`), JPEG or PNG, min **72 DPI**, max **5 MB**.
- **Strict Prohibitions:** **No embedded text overlays, no slogans, no baked-in brand logo, and no fake `"Shop Now"` CTA buttons.**
- **Funnel-Tailored Visual Strategy:**
  - *Top-of-Funnel (New-to-Brand / Category Audiences):* Lifestyle problem-solving scene showing the product in a real human environment.
  - *Bottom-of-Funnel (Views Remarketing / Product Detail Retargeting):* Crisp, close-up hero angle highlighting tactile material quality and physical build.

#### Sponsored Display Video
- **Dimensions & Encoding:** Min **1080p (`1920 × 1080`)**, `16:9` horizontal standard (`9:16` vertical on supported placements), **MP4 (H.264)** container, **AAC/MP3** audio (`128 kbps / 44 kHz`), ≥15 FPS (`24/25/30` FPS recommended), 2–4+ Mbps, max **500 MB**.
- **Duration:** 6 seconds – 3 minutes (**≤15 seconds strongly recommended** for completion & CTR).
- **Mandatory Rules:**
  - **Autoplays muted** — communicate the value visually within the **first 3–5 seconds** using bold, minimal captions or pure visual demonstration.
  - **Zero letterboxing / pillarboxing** (black bars cause automatic rejection).
  - **Never bake in** customer reviews, star ratings, prices, discounts, fake play buttons, or harsh flashing cuts.

---

### 3. Sponsored Products Video ("One Video Per Feature" Multi-Video Update) & Sponsored Brands Video (SBV)

Amazon's **Sponsored Products Video** evolution moves advertisers away from generic all-in-one brand commercials toward **modular, feature-isolated clips per ASIN**:

| Rule / Update | Sponsored Products Video (Multi-Video Update) | Sponsored Brands Video (SBV) |
| :--- | :--- | :--- |
| **Videos per Product (ASIN)** | Upload **1 to 5 feature-focused videos per ASIN** in an ad group. Amazon dynamically selects & displays **up to 3 contextual thumbnails** matching the shopper's query intent. | Typically 1 primary brand/product story video per ad (`videoAssetIds` in SB v4), tested via A/B creative variants. |
| **Creative Focus** | **Strict "One Feature per Video" rule** — each clip isolates **one concrete product feature in action** (e.g., Clip 1: Waterproof test, Clip 2: Quick setup/assembly, Clip 3: Ergonomic fit/scale). | Holistic hero story: problem → product in use → brand reinforcement (6–45s; **15–30s sweet spot**). |
| **Audio Behavior** | **Audio is stripped completely on upload.** The video *must* work 100% silently with unmistakable physical demonstration. | Autoplays **on mute** (tap-to-unmute); bold, high-contrast on-screen captions are critical for mobile feeds. |
| **Product Framing Rule** | Physical product must occupy **≥50% of the video frame** for instant mobile thumbnail recognition. | Product shown prominently in the **first 3 seconds** before any logo sting. |
| **Technical Specs** | MP4 or MOV, `16:9` (or `9:16` mobile), `1920 × 1080` rec, ≤500 MB, min **6 seconds**. | MP4 or MOV, `16:9` / `9:16`, min `1280 × 720` (`1920 × 1080` rec), ≤500 MB, **6–45 seconds**. |
| **Strict Filename Convention** | `ASIN_<ASIN>_<Feature-Slug>.mp4` (e.g., `ASIN_B0EVR1PACK_Waterproof-Test.mp4`) to prevent multi-video confusion & automated rejections. | Descriptive campaign/variant slug (`everleaf_sbv_trail_15s_v2.mp4`). |
| **Hard Rejection Triggers** | **No static image slideshows**, **no bare 360° product spins** without real-world context, no letterboxing, no emojis/emoticons, no external logos (outside real product packaging), no time-sensitive promo text (`"On Sale Today"`), no harsh lighting jumps. | Same visual quality & anti-deception rules + zero unsubstantiated claims, star ratings, or fake Amazon UI buttons. |
| **AI / Synthetic People Policy** | **Mandatory disclosure tagging** whenever hyper-realistic AI-generated humans/models appear in video creatives. | Same synthetic-person disclosure requirement. |

> **Note on Amazon-Assembled Video:** Amazon enables auto-assembled PDP video stitching by default if no custom SP videos are uploaded. Uploading dedicated, feature-isolated clips through AdFlight + DataDoe ensures your highest-converting product differentiators win the dynamic 3-video thumbnail slots instead of generic PDP cutdowns.

---

## Part 2 — How AdFlight's AI Constructs Better Amazon Creatives

Most generic AI ad generators fail on Amazon because they bake glossy text overlays directly into images (instant Amazon moderation rejection), exceed 50 characters, use promotional fluff, or generate generic slideshow videos.

AdFlight solves this with a **5-Stage Format-Aware AI Creative Architecture**:

```mermaid
flowchart TD
    S1["Stage 1: Apify SERP Pattern Mining\n(Extract winning hooks, visual motifs & whitespace gaps)"]
    S2["Stage 2: Amazon Format Blueprinting\n(SB Product Collection | SD Image | SBV 15s | SP 1-Feature Video)"]
    S3["Stage 3: Decoupled Generation\n(Text-Free Visual Prompt + <=50-char Compliant Copy / Silent Video Shotlist)"]
    S4["Stage 4: Automated Pre-Moderation Gate\n(amazon_compliance.py: char limit, banned claims, framing, filename, AI disclosure)"]
    S5["Stage 5: DataDoe Split-Test Feedback Loop\n(CTR / CVR / ROAS winners -> AI Strategist -> Next Prompt Priors)"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S2
```

### Stage 1 — Apify Competitive Pattern Extraction
- Cleans raw Apify Amazon SERP scrapes ([`apify_service.py`](../backend/app/services/apify_service.py)) and clusters competitor headlines by **angle** (durability, sustainability, ergonomic proof, social proof) and **visual type** (isolated studio pack vs. human-in-scene lifestyle).
- Identifies **creative whitespace** — angles competitors are *ignoring* on page 1 for the target keyword.

### Stage 2 — Format-Aware Creative Blueprinting
Rather than sending a one-size-fits-all prompt to Gemini or OpenAI, AdFlight selects a strict Amazon creative blueprint based on `ad_type`:
- **`Sponsored Brand`**: Generates a ≤50-char benefit headline + concise supporting copy + a **1.91:1 text-free, logo-free lifestyle image brief** showing the hero product in real-world use.
- **`Sponsored Display`**: Generates a **funnel-matched visual brief** (lifestyle problem-solving for upper-funnel; crisp material close-up for retargeting) with zero embedded text, zero baked-in logo, and zero CTA overlays so Amazon's native price/Prime/star module integrates cleanly.
- **`Sponsored Brands Video`**: Generates a **15–30s mute-first storyboard** with a 0–3s visual hook, high-contrast on-screen caption cues, and clean brand-store CTA.
- **`Sponsored Products Video` (One Feature per Video)**: Decomposes a single ASIN into **up to 5 isolated single-feature micro-scripts** (each 6–15s, **100% silent / audio-stripped**, **≥50% product frame coverage**, real-world action—never a slideshow or bare 360° spin—plus an automatic `ASIN_<asin>_<Feature>.mp4` filename and synthetic-human disclosure flag).

### Stage 3 — Decoupled Visual vs. Copy Generation
Amazon rejects custom images containing embedded typography or logos. AdFlight enforces a strict separation:
1. **Copy Track**: Generates strictly bounded `headline` (`≤50` chars), `body_copy`, and `cta_text`, injecting negative constraints against ALL CAPS, superlatives (`"best seller"`, `"#1"`, `"cheapest"`), and ephemeral urgency (`"sale ends today"`).
2. **Visual / Storyboard Track**: Emits a **clean visual art-direction prompt** explicitly forbidding overlaid text, badges, borders, watermarks, letterboxing, or fake UI controls, while anchoring on the brand's uploaded assets from the Asset Library.

### Stage 4 — Automated Pre-Moderation Compliance Gate (`amazon_compliance.py`)
Every generated variant runs through [`backend/app/services/amazon_compliance.py`](../backend/app/services/amazon_compliance.py) (also callable directly via `POST /api/v1/studio/compliance-check`) before hitting Brand/Agency review or DataDoe:
- Enforces **50-char** US/EU (`25-char` JP) headline bounds.
- Flags **ALL CAPS**, excessive punctuation (`!!`, `??`), and Amazon-banned promotional/unsubstantiated phrases.
- Outputs format-specific **pre-flight verification checks** (1200×628 text-free image rule, 400×400 logo rule, ≥50% product framing & silent-first checks for SP Video, synthetic-human disclosure flag).
- Computes a **Moderation Readiness Score (0–100)** so agencies catch rejection risks *before* wasting 24–48 hours in Amazon moderation review.

### Stage 5 — Closed-Loop Split-Test Learning (DataDoe → AI Strategist → Next Batch)
Once approved creatives launch via DataDoe, AdFlight syncs **Variant A vs. Variant B CTR, CVR, and ROAS** back into `SplitTest`. The **AI Strategist** extracts concrete lift drivers (e.g., *"human-in-scene golden-hour lifestyle beat isolated studio shot by +38% CTR and +43% ROAS"*) so the next AI Studio prompt systematically builds on proven winning creative elements rather than guessing.
