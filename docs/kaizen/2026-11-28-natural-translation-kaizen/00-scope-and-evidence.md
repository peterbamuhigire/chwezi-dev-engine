# Scope and evidence

The application slice covers interface text by market, whole-message variants
and mechanical release checks. The existing UX writing reference already owns
tactical copy and basic pseudo-localisation. The experiment extends that route
within the existing skill count. The [frozen record](01-baseline-scorecard.md)
covers French in Rwanda, Kiswahili in Tanzania, Luganda in central Uganda, and
an English control brief.

Preflight started on clean `main` at `694ef01bd90deb38dc2125dd1450ce42dc8bbfea`,
tracking `origin/main`. The local cycle branch is
`kaizen/2026-11-28-natural-translation-kaizen`. The bounded Windows process check
found no matching running Python Jidoka driver.

Evidence accessed 28 November 2026:

- CLDR 49 was released 22 October 2026. French cardinal categories include
  `many` and integer zero matches `one`. Swahili and Ganda list `one` and
  `other`. [Unicode release](https://cldr.unicode.org/downloads/cldr-49) ·
  [Plural rules](https://www.unicode.org/cldr/charts/49/supplemental/language_plural_rules.html)
- Node documents configuration-specific ICU support. On the observed Windows
  Node 24.8.0 build (ICU 77.1, CLDR 47), `fr-RW`, `sw-KE`, `sw-TZ` and
  `lg-UG` passed date and number lookup and resolved plural rules at language
  level. No Luganda collator was available. A shipped browser or mobile build
  needs its own probes. [Node ICU support](https://nodejs.org/api/intl.html) ·
  [ECMA-402](https://tc39.es/ecma402/#sec-supportedlocales)
- No book text or examples were used in this independently authored slice.
  The model review is summarised in the [validation record](04-validation-record.md).
