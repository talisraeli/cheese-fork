# Vendored libraries

The libraries under `modules/` are committed copies, loaded by `index.html` with `<script>` tags.
They aren't in `pnpm-lock.yaml`, so no tool tells when one has a known vulnerability. This is a
manual inventory; versions are read from the file headers. Update it when a library changes.

| Directory | Library | Version | Notes |
| --- | --- | --- | --- |
| `fullcalendar/lib/jquery.min.js` | jQuery | 3.3.1 | Before 3.5.0, which fixed XSS in `htmlPrefilter` (CVE-2020-11022, CVE-2020-11023). |
| `fullcalendar/lib/jquery-ui.min.js` | jQuery UI | 1.12.1 | Before 1.13.2, which fixed XSS in some widget options (CVE-2021-41182/41183/41184, CVE-2022-31160). |
| `bootstrap-rtl/` | Bootstrap (RTL build) | 4.0.0 | Before 4.1.2/4.3.1, which fixed XSS in tooltip, collapse and data attributes (CVE-2018-14040/14041/14042, CVE-2019-8331). |
| `fullcalendar/` | FullCalendar | 3.8.2 | Version 3 is no longer maintained. |
| `popper/` | Popper.js | 1.12.9 | |
| `OverlayScrollbars/` | OverlayScrollbars | 1.12.0 | |
| `jsdiff/` | jsdiff | 3.5.0 | |
| `jssha/` | jsSHA | 3.1.2 | |
| `jquery.ui.touch-punch/` | jQuery UI Touch Punch | 0.2.3 | |
| `fontawesome/` | Font Awesome Free | 5.3.1 | |
| `dark-mode-toggle-0.14.6.min.mjs` | dark-mode-toggle | 0.14.6 | |
| `bootstrap4-dialog/`, `selectize/`, `intro.js/`, `ics.js/`, `color-hash/`, `fullcalendar/lib/moment.min.js` | | no version in the files | Find it from the upstream release that matches the file before updating. |

The page loads data that it renders as HTML through its own templates (`src/lib/template.ts`),
which escape values, so the XSS issues above only matter where a library renders markup from
options or data attributes that the site doesn't set from user input. They are still worth
removing the next time a library is touched.

## Moving them to npm

Not done yet, because the copies may carry local changes (`bootstrap-rtl` is a fork, and
`intro.js` has a `min_original` file next to the minified one) and every page needs a check in a
browser after a change. A safe order:

1. jQuery, then jQuery UI, then Bootstrap: install the same major versions from npm, copy the
   files in `tools/site.ts` like the other site files, and check the calendar, dialogs and
   tooltips.
2. The rest, one library per change.
