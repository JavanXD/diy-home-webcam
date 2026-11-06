# DIY Home Webcam on a Raspberry Pi: LAN-first, privacy-masked, Cloudflare-free public JPEG

**Suggested slug:** `diy-home-webcam-raspberry-pi-cloudflare-r2`
**Suggested categories:** Dev, AppSec (blog uses `sec` for AppSec)
**Suggested tags:** `raspberry-pi`, `cloudflare`, `self-hosting`, `iot`, `privacy`
**Suggested cover:** daytime public landscape frame (privacy-masked, with site/temp badge) — or `docs/diy/images/pi-full-setup.jpg` (shelf setup) as the hero; both already exist in the DIY repo.
**Publishing note:** blog.javan.de is a static mirror of WordPress (`javan.de` REST API → `content/posts/*.json` with HTML bodies). Publish by pasting the sections below into a new WordPress post (Gutenberg converts the headings/code blocks cleanly), set the slug above, add the cover as featured image, then run `npm run sync` in the blog checkout. For WordPress, upload the images below as media and re-link; the mermaid diagram needs to be exported as an image or redrawn as a figure since Gutenberg has no mermaid block.

---

I run a public webcam for Ferienpark Schellbronn — a holiday park in the Northern Black Forest. The live image sits on the park's webcam page at [ferienpark-schellbronn.de/de/webcams](https://www.ferienpark-schellbronn.de/de/webcams/) with a standalone deep-link view at [webcam.ferienpark-schellbronn.de](https://webcam.ferienpark-schellbronn.de/). Behind it is a Raspberry Pi 5 with an HQ camera staring out of a window — and a small open-source pipeline I built to avoid exactly what the webcam market wants to sell you: a cloud account, a subscription, and a video stream hosted on someone else's retention policy.

The project is public at [github.com/JavanXD/diy-home-webcam](https://github.com/JavanXD/diy-home-webcam) (MIT). There is a flashable Pi image on the [Releases page](https://github.com/JavanXD/diy-home-webcam/releases) (`home-webcam-v0.1.0-lite.img.xz`). This post is the engineering story: why I built it, which problems it actually solved, why pi-gen is the unsung hero, how the whole public side stays inside Cloudflare's free tier, and the gotchas I collected along the way.

![The reference build on a shelf: Raspberry Pi 5 with camera, NVMe hat, and power supply, ready to look out of a window](docs/diy/images/pi-full-setup.jpg)

## Why: a holiday-park webcam without cloud-camera lock-in

Requirements were simple and oddly hard to buy off the shelf:

1. **One public still image** (JPEG, ~1/min), not a video stream. Guests check the weather and the view; nobody needs 30 fps of a church tower.
2. **LAN-first.** The full-resolution original never leaves the house. A private variant stays on the home network for Home Assistant and local viewing.
3. **Privacy by construction.** Neighbor windows get masked *before* anything is uploaded. Masks that are a few pixels too small still leak — so the masking UI had to be visual, on the real frame, not coordinates in a YAML file you squint at.
4. **No cloud-camera vendor.** No account-bound camera, no RTSP exposed to the internet, no port forwarding. The Pi pushes one file outbound to object storage; the internet never reaches into the LAN.

The architecture that fell out of this is deliberately boring: two systemd services on one Pi. `webcam-camera` on `:8080` captures (or serves a maintenance placeholder when the sensor is missing). `webcam-pipeline` on `:8090` acquires the frame, renders variants (crop, masks, overlays), serves the private JPEGs on the LAN, and optionally uploads one public variant to S3-compatible storage. A Cloudflare Worker serves the public JPEG plus a small branded landing page from a custom domain. Home Assistant is an optional consumer of the private LAN URL — nothing more.

```mermaid
flowchart LR
    subgraph LAN["Home LAN (trusted, no login)"]
        HQ["HQ camera"] --> C8080["webcam-camera :8080<br/>capture / maintenance placeholder"]
        C8080 --> P8090["webcam-pipeline :8090<br/>crop, masks, overlays"]
        P8090 --> PRIV["Private JPEGs<br/>(LAN only)"]
        PRIV --> HA["Home Assistant<br/>(optional consumer)"]
    end
    P8090 -- "push 1 public JPEG (~1/min)" --> R2[("R2 / S3 bucket<br/>single live key")]
    R2 --> W["Cloudflare Worker<br/>JPEG + landing page"]
    W --> PUB["Custom domain<br/>public JPEG + branded page"]
```

*Architecture: two services on one Pi. The LAN side stays private (full-resolution original and unmasked variant never leave the house); exactly one masked public JPEG is pushed outbound to object storage, and the Worker serves it from the custom domain. Nothing on the internet reaches into the LAN.*

![Pipeline home page on the LAN, showing service status and navigation to the camera, variants, and setup pages](docs/diy/images/lan-camera-home.jpg)

Local smoke test needs no Pi and no Cloudflare account: `make test` plus `./scripts/smoke-local.sh` renders variants into a local folder.

## Problems solved (the ones worth copying)

**Privacy masks you can drag.** The Variants UI (`:8090/variants/ui`) draws a cyan crop rectangle on the full camera frame and yellow mask rectangles on the served preview. Masks support blur, pixelate, or black, with optional YAML labels that are never burned into the JPEG. A daylight tuning pass landed eight tight window rects on the landscape variant; the private variant stays unmasked on the LAN. Rule of thumb, now documented: re-tune masks every time the camera is bumped — there is even a checklist for it.

![Variants UI with privacy masks: yellow rectangles cover neighbor windows on the served preview (scrubbed example frame)](docs/diy/images/lan-variants-masks.jpg)

**Trust-LAN instead of a login wall.** Both LAN ports intentionally have no login. The home network is the trust boundary — the same assumption your printer and router admin already make. This was a conscious decision against shipping basic-auth theater on a local appliance: the controls that matter are not port-forwarding the UI, using SSH keys, and keeping the setup AP off after onboarding. The security docs say this out loud, including what is *not* shipped (LAN TLS, fail2ban, enterprise hardening) and why.

**Unique Setup AP password.** First boot without a home-Wi-Fi profile brings up a `Webcam-Setup` SSID — but with a **per-device WPA2 password** derived from the board serial / machine-id, printed to `/boot/firmware/webcam-setup.txt` and shown in the Setup UI while you are on the AP. No shared README password. The AP tears itself down after a successful home-Wi-Fi join and never comes back while a home profile exists. Imager-flashed SSH keys are preferred; password SSH is disabled on first boot when `authorized_keys` is present.

**Stamp-accurate refresh.** The landing page and the park's `/webcams` embed used to schedule the next fetch from *page-open time* — while the JPEG's actual publish time drifted. The fix: the Worker returns `Last-Modified` and `X-Webcam-Uploaded-At` (from R2 overwrite time, preferring pipeline `captured-at` metadata), and clients schedule next-minute-plus-jitter from *that stamp*. The "last updated" label finally agrees with the pixels.

**A tower crop and a solar schedule.** Public output follows sunrise/sunset (or fixed times, or always-on); at night the Pi uploads a placeholder instead of a black frame while the private LAN JPEG stays live. A second portrait variant (9:16 steeple zoom) exists alongside the 16:9 landscape — same pipeline, different YAML, not published by default. Cover-fit rendering means crops never stretch; the only intentional stretch in the codebase is an explicitly-named artistic knob.

![Crop editor: the cyan rectangle selects the public 16:9 landscape region on the full camera frame](docs/diy/images/lan-variants-crop.jpg)

![Publish schedule card: solar (sunrise/sunset), fixed-time, or always-on modes with night placeholder behavior](docs/diy/images/lan-schedule.jpg)

**Opt-in overnight updates.** Pipeline home has an Updates card: an opt-in *check overnight* against the public DIY repo (default off, ~03:00 local), notify in the UI, manual Apply that syncs allowlisted code paths and restarts services without touching camera YAML, runtime data, or secrets. No silent auto-deploy in v1. OS packages (`apt`) stay a separate, honest step.

**CI security scanners.** The CI workflow runs gitleaks, Bandit, pip-audit, ShellCheck, actionlint, and `npm audit` on the webhosting tree — free OSS checks, documented as exactly that (not a conformity assessment). The security baseline also aligns with the *spirit* of the EU Cyber Resilience Act — unique defaults, disclosure via private advisories, updateability — while stating plainly that it is not certification.

## pi-gen, and why it is great

The most satisfying part of this project is the flashable image. [pi-gen](https://github.com/RPi-Distro/pi-gen) (pinned to `bookworm-arm64`, 64-bit Lite for the Pi 5) builds `home-webcam-*.img.xz` in GitHub Actions via a manual-dispatch **Build Pi image** workflow. Flash it, boot, join Wi-Fi (or the Setup AP), open `http://home-webcam.local:8080/`. Done.

![Camera module assembly: HQ camera board, ribbon cable, and lens before mounting](docs/diy/images/pi-camera-assembly.jpg)

Why pi-gen deserves more love:

- **Reproducible appliance images.** `image/config` is a dozen lines (`RELEASE=bookworm`, `ARCH=arm64`, hostname, first user) plus a `stage-webcam` that installs the repo payload and a first-boot script. The image defaults are generic (`example` camera, empty secrets) — site-specific files live in a gitignored `private/` overlay that never enters the image.
- **First-boot personalization.** Unique AP password and emergency console password are written to the boot partition on first boot, not baked into the image. No two flashes share credentials.
- **CI-built, release-attached.** The workflow uploads the artifact and attaches it to the GitHub Release, so the README can point at a file instead of a build tutorial. Long builds (~1–2 h) stay off the per-push path by design.

If you self-host anything on Pis for other people (family, clubs, holiday homes), pi-gen turns "clone my SD card" into a real release process.

## The free Cloudflare part

The public side — R2 bucket, Worker, custom domain — runs entirely on free-plan primitives:

- **R2** holds one live JPEG key (history upload defaults to off; daylight frames stay on the Pi for local timelapse MP4/GIF builds instead).
- **The Worker** serves the JPEG with short edge caching (`max-age=60` + stale-while-revalidate), 404s private/history prefixes, and serves `robots.txt`/`sitemap.xml` worker-first so a cached asset-404 can never stick.
- **Custom domain only.** Once the domain is attached, `workers_dev` and `preview_urls` are `false`. The platform URLs are not a second public origin.
- **No Cloudflare Images, no paid anything.** Branding is an HTML chip plus a small site/temp badge burned into the public frame — no image-resizing product needed.
- And if you do not want a Worker at all: the documented path is a **public-readable object URL hotlinked as `<img>`**. The Pi only uploads an object; anything that renders an image can use it.

Cost profile on purpose: 60 s poll, history every 5 min at most, ETag-conditional acquire, one published variant.

## Learnings (embedded, so you do not have to)

- **QEMU cross-build gotcha.** pi-gen's docker build on `x86_64` runners needs `qemu-aarch64-static` + binfmt on the host, or the arm64 stage fails in confusing ways. The build script installs it when missing — and the workflow does the same explicitly. Also: pin pi-gen to `bookworm-arm64`; `master` tracks trixie/armhf and breaks `RELEASE=bookworm`.
- **Deploy-Worker asset tracking.** The Worker repo once symlinked `webhosting/site` into the gitignored `private/` overlay — which meant CI checked out a repo with no site directory and the deploy failed. Fix: track the real files in the ops repo; let the *export script* stub them for DIY. Symlinks into ignored directories and CI do not mix.
- **`sudo -S` for pipeline restarts.** Restarting the pipeline unit from scripts needs a password-fed sudo (`sudo -S`) in environments without a TTY — easy to forget when your interactive SSH session never prompts.
- **mDNS is flaky; show the IP.** Android browsers often will not resolve `*.local`. The Setup UI's *Find this Pi* card shows hostname, mDNS name, and current/last LAN IPv4 — and the join-success banner leads with the IPv4. Users screenshot that banner; design for it.

![Setup UI Find-this-Pi card: hostname, mDNS name, and current LAN IPv4 so users can reach the Pi even when .local resolution fails](docs/diy/images/lan-setup-find-pi.jpg)

- **`export-diy-public` and the `private/` overlay.** The ops checkout is private; the DIY repo is a separate clean-history repo built by `scripts/export-diy-public.sh`. Site-specific cameras, Home Assistant packages, Worker branding, and internal notes live under gitignored `private/` with symlinks at canonical paths; the exporter drops the symlinks, installs `examples/` at the real paths, and writes a neutral placeholder Worker page. Invariants that keep this green: never commit site files outside `private/`, keep `examples/` bootable as-is, and strip the ops-only workflows (Deploy Worker, R2 prune) from the DIY tree so a fresh fork has green CI with zero secrets.

## Try it

Flash the image from the [DIY releases](https://github.com/JavanXD/diy-home-webcam/releases), or start with the [shopping list](https://github.com/JavanXD/diy-home-webcam/blob/main/docs/diy/SHOPPING-LIST.md) (minimum kit first: Pi 5, HQ camera, CS lens, SD card, USB-C PD supply — NVMe and hats are reference-build extras) and the [build guide](https://github.com/JavanXD/diy-home-webcam/blob/main/docs/diy/BUILD.md). Publish can stay **off** — LAN plus Home Assistant is a complete project on its own. When you are ready, add one S3-compatible bucket and optionally the Worker landing.

Live reference: the Ferienpark Schellbronn webcam ([standalone page](https://webcam.ferienpark-schellbronn.de/) · [park webcams overview](https://www.ferienpark-schellbronn.de/de/webcams/)). Code: [JavanXD/diy-home-webcam](https://github.com/JavanXD/diy-home-webcam), MIT.
