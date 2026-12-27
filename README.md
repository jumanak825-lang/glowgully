# Glow Gully - faceless beauty Reels & carousels on autopilot (with your approval)

Every morning a cloud job:

1. **Researches** beauty/skincare products in demand in India right now (Claude with web search),
   only from brands with affiliate programmes you list in `config.yaml`.
2. **Writes** a 20-25 s Reel script from the brand's official page, then runs it through a
   **compliance filter** (CCPA / ASCI / Drugs & Magic Remedies Act / Cosmetics Rules wording).
3. **Renders both formats** from the same script:
   - a 1080x1920 **Reel** with the product photo, captions, AI voiceover and an on-screen `AD | Affiliate link | AI voice` label
   - a 5-slide 1080x1350 **carousel** with `AD | Affiliate link` on every slide
4. **Emails both to you.** Reply `YES` (planned format), `YES REEL`, `YES CAROUSEL` or `NO`.
   Add your affiliate link to the reply if it wasn't made automatically.
5. Within 30 minutes of your YES it **posts** via Instagram's official API and adds the
   product to your **link-in-bio page**.

Faceless by design: no real or AI-generated person. An AI "person" would need prominent AI labelling,
counts as an endorser under the CCPA guidelines, and can't truthfully claim to have used anything.

Runs free on GitHub Actions - your laptop can be off. Claude runs on your Claude subscription (no API bill).

---

## One-time setup (about 45 minutes)

### 1. Instagram
Make the new account, then: Profile > menu > Settings > **Account type and tools > Switch to professional > Creator**.

### 2. A Gmail for the bot
1. Create a new Gmail (e.g. `yourpage.bot@gmail.com`).
2. Turn on **2-Step Verification**: myaccount.google.com > Security.
3. Create an **App password**: myaccount.google.com/apppasswords > name it "insta bot" > copy the 16 letters.

The bot sends drafts from this address to your normal email and reads your replies here.

### 3. Claude token (uses your subscription)
In a terminal on your laptop:
```
claude setup-token
```
Copy the token it prints (starts with `sk-ant-oat...`).

### 4. Instagram API token (Meta developer app - free)
1. Go to **developers.facebook.com** > My Apps > **Create app**.
2. Use case: **"Manage messaging & content on Instagram"**.
3. Open **Instagram > API setup with Instagram login**.
4. Under **App roles > Roles**, add your Instagram account as an **Instagram Tester**. Then accept the
   invite in the Instagram app: Settings > Website permissions > Apps and websites > Tester invites.
5. Back in API setup, under **Generate access tokens**, click **Add account**, log in and allow
   `instagram_business_basic` and `instagram_business_content_publish`.
6. Copy the **access token** and the **Instagram user ID** shown next to the account.

The app can stay in Development mode - you only post to your own account, so no App Review is needed.

### 5. GitHub
1. Push this folder to a **public** GitHub repo. Public is needed for free link-page hosting and
   unlimited free Actions minutes. Secrets stay private.
2. Repo > **Settings > Secrets and variables > Actions > New repository secret**. Add:

| Secret | Value |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | token from step 3 |
| `BOT_EMAIL` | the bot Gmail address |
| `BOT_EMAIL_APP_PASSWORD` | the 16-letter app password |
| `APPROVER_EMAIL` | **your** email (only replies from it are accepted) |
| `IG_ACCESS_TOKEN` | token from step 4 |
| `IG_USER_ID` | user ID from step 4 |
| `GH_PAT` *(optional)* | a fine-grained GitHub token with "Secrets: read & write" on this repo, so the weekly token refresh can update `IG_ACCESS_TOKEN` itself |

3. **Settings > Pages**: Source "Deploy from a branch", branch `main`, folder `/docs`.
   Your link page will be at `https://jumanak825-lang.github.io/glowgully/`. **Put that URL in your Instagram bio.**
4. **Actions** tab > enable workflows.

### 6. Affiliate programmes
Join the programmes for the brands you want: directly (e.g. Nykaa NAP, brand programmes) or through a
network such as **Cuelinks, EarnKaro, INRDeals or vCommission**. Then in `config.yaml`:
- keep only those brands in `brands:`
- optionally add a link template under `affiliate_links:` so links are made automatically.
  Otherwise just paste the link when you approve: `YES https://...`

### 7. First run
Actions > **Create draft reel** > **Run workflow**. Check your email in about 10 minutes and reply `YES`.

---

## Daily use
- 07:00 IST: draft email arrives with the reel and the carousel slides attached.
- Look at them, check the facts against the brand page link in the email, then reply:
  - `YES` - post today's planned format (`default_format` in config.yaml; `alternate` switches reel/carousel)
  - `YES REEL` or `YES CAROUSEL` - choose the format
  - add `https://your-link` anywhere in the reply to use that affiliate link
  - `NO` - drop it
- Unanswered drafts expire after 48 h.
- You get an email when it's live, or if posting fails.

## Changing things - `config.yaml`
`drafts_per_run`, `default_format`, `brands`, `tts_voice`, disclosure texts, banned phrases. For background music, drop
royalty-free `.mp3` files into `assets/music/`. Only use music you have the rights to.

## Test locally
```
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m bot.create --local     # renders into out/, no email
copy .env.example .env   (fill it in)
.venv\Scripts\python -m bot.setup_check        # tests Gmail + Instagram connections
```

## Legal guardrails built in (India)
- Disclosure on **every** post: first line of the caption, plus an on-screen label for the whole reel
  and on every carousel slide (ASCI says a bio-only disclosure is not enough).
- No first-person "I tried / I use" claims: the page is a curator, not a reviewer (CCPA endorsement guidelines).
- Banned cosmetic claims filter: cure, heal, permanent, fairness/whitening, hair regrowth, "clinically
  proven", "dermatologist recommended", "100%", "chemical-free", "#1 in India", etc.
- Facts and prices only from the brand's official page.
- AI voiceover is labelled (IT Rules amendment 2026 on synthetic content), plus Instagram's `is_ai_generated` flag.
- You approve every post - **you remain legally responsible for what goes out.**
- Affiliate income is taxable. GST registration is needed only above Rs. 20 lakh turnover a year.

This is not legal advice - for anything unusual, ask a lawyer or check ascionline.in.
