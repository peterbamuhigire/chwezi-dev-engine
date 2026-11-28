# Shipping interface copy in another language

Take one screen and trace its labels to the actual action, the record it changes and the status the
backend returns. Write down the country and language, who uses the screen, what they need to do,
the expected level of formality, and the established product terms. If the market or register is
undecided, settle that before writing. Add key names, screenshots, representative values and the
width of the container to the brief. Keep names, brands and IDs as supplied.

Repair the English when one label refers to two actions. A service request, a reserved slot and a
customer's history can be three records. Check which record is absent before drafting an empty
state, which one the primary button creates, and what Delete removes. Keep a term sheet with the
decision, the authority for it and all keys that use the term. Draft the entire message from that
meaning. For the **Read the screen alone** pass, close the English and follow the screen's
actions in order. Reopen the source to check facts, reversibility, amounts and names. Hand off
the draft, brief and term sheet with screenshots and short questions on uncertain wording.

| Draft market | Mistake seen in repair-app copy | Check before choosing the wording |
|---|---|---|
| French in Rwanda | The French `one` branch can be used for zero and suggest a collection is available. | Keep the zero message explicit. Confirm what is ready and whom the wording addresses. Keep agreement with the named entity when its gender changes. |
| Kiswahili in Tanzania | “Risiti 1 haipo” can read as receipt number 1 rather than one missing receipt. | Put the quantity in a construction that cannot label a receipt. Work through the whole clause so the noun class controls demonstratives, adjectives and verb forms. Never substitute device count for job count. |
| Luganda in central Uganda | “Emirimu gyange” can sound like an employee's task list. “Ewedde okuddaabirizibwa” states completion and can leave pickup status unstated. | Give the customer a short repair-specific label and state readiness when pickup is actually available. Ask about the market’s Save, booking and receipt terms before marking them approved. |

## Message resources and runtime checks

- Give every state one complete message and named argument values with types. A person's name
  can be a salutation and a formatted amount can sit after a label. A substitute noun that
  changes class, gender, or related wording needs a separate message or a complete grammatical
  variant. Review usage sites for concatenated fragments.
- Use the installed CLDR-based selector or message engine to choose the whole clause.
  [Unicode CLDR 49](https://www.unicode.org/cldr/charts/49/supplemental/language_plural_rules.html)
  specifies cardinal `one/many/other` for French and `one/other` for Kiswahili and Luganda.
  Test 0, 1, 2 and a million. Where the domain accepts fractions, test the precision the
  interface displays. French can use `one` for 0; specify an exact zero case wherever a zero
  result changes the user's next action.
- Check locale negotiation separately for dates, currency and numbers, collation and plural
  rules in the built app. Record requested and resolved locales and the instant, time zone
  and ISO currency in test data. A Node 24.8.0 / ICU 77.1 probe found date and number support
  for `fr-RW`, `sw-KE`, `sw-TZ`, `lg-UG`. These tags use parent-language plural rules.
  The same runtime had no `lg-UG` collator. Keep the Luganda catalogue and use agreed existing
  ordering or a tested explicit fallback for that sorting service. Approval is specific to
  the shipped runtime, which can have different ICU data.
  [Node internationalisation support](https://nodejs.org/api/intl.html) ·
  [ECMA-402 locale matching](https://tc39.es/ecma402/#sec-supportedlocales)
- In CI, check per-locale key and argument coverage, plural branch coverage and the saved review
  state for the exact message version. Pseudo-localise only the text spans and keep argument
  names intact. Use flexible sizing and wrap where the action stays clear. On the supported
  devices record measured fit per language with real buttons, tabs, errors and destructive
  confirmations. Keep complete accessibility names, and test notification text and privacy
  on the receiving surface.
- Release French, Kiswahili and Luganda strings only after a named, qualified reviewer of the
  intended market signs the exact version. The reviewer packet contains the draft, brief,
  approved terms, screenshots and each unresolved phrase. Before review, label the drafts
  `NOT ASSESSED: native review`. A model or a passing linter does not establish naturalness.

Try the offline [example inspector](inspect-locales.mjs) and its [draft data](message-fixture.json).
They check a flat fixture of full messages with simple named slots. In a production ICU catalogue,
connect the actual message parser and add assertions for rendered sentences and button widths.
Run `python -B -m pytest tests/test_localised_strings_example.py` with Node available to exercise
normal preview, missing signoff, altered slots, and changed message text after signoff.
