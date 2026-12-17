# 7. Mobile and installable PWA

Files: `templates/base.html`, `templates/gym/worker.js`, `gym/{views,urls}.py`, `static/gym/{main.css,app.js,icon.svg,icon-192.png,icon-512.png,plates.svg}`.

Open the dashboard, member directory, profile, payment form and reports at phone, tablet and desktop sizes. Check for horizontal scrolling and verify the on-screen actions work by touch. Printable views hide navigation and action buttons. The browser can offer Install/Add to Home Screen on a supported device with a secure origin (HTTPS, or localhost on the same device). iOS installation uses the browser's Add to Home Screen route where it is available; no App Store account is needed. Installation and notifications vary by browser. The worker has no cache or fetch handler, so there is no offline access to member records, receipts or reports. Dashboard reminders still work when device notification permission is unavailable.
