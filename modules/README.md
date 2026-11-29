# Self-paced lessons

One YAML file per lesson, named `YYYY-MM-DD-short-name.yaml` (the class day it
replaces). Loaded by `modules.py` at start-up; a file with a problem is listed
on Teacher dashboard → Self-paced lessons and not shown to anyone. Students
see a lesson once the teacher publishes it.

```yaml
slug: 2026-11-30-place-where          # in the URL; never change it once students have started
title: "Where? Where from? The ablative of place"
date: 2026-11-30                      # the class day it replaces
week: 2026-11-30                      # Monday of that week
source: "Week 14 class packet, Day 1; slide deck"
intro: "One or two sentences on the first screen: what today is."

sections:                             # in order; kinds: vocab, learn, reading, exit
  - kind: vocab
    title: New words
    why: "One line in the box on the section's first screen."
    words: week_of_nov_30             # every word that week in vocab.yaml,
    # words: [cum, sine, "in (+ abl.)"]   # or these headwords (vocab.yaml `latin:`)

  - kind: learn
    title: The ablative of place
    why: "..."
    screens:
      - page: |                       # a slide, rebuilt: a little markdown
          ## A heading
          A paragraph with **bold** and *Latin in italics*.

          - a list
          - of points

          | | One | More than one |
          |---|---|---|
          | 1st | *-ā* | *-īs* |
        image: 2026-11-30/map.png     # optional, from static/modules/

      - check: choice                 # a check for understanding
        ask: "Which word is in the ablative?"
        latin: "Puella in silvā ambulat."     # shown in italics (or show: for English)
        options: ["silvā", "Puella", "ambulat"]
        answer: "silvā"               # the right option's text
        explain: "*silvā* ends in **-ā** after *in*: ablative."   # one line, after a miss
        again:                        # the "new one" after a miss (same keys; check type
          ask: "..."                  #  defaults to the same). Without it, the same
          latin: "..."                #  question comes back with its choices reshuffled.
          options: [...]
          answer: "..."
          explain: "..."

      - check: type                   # typed; macrons and capitals don't matter
        ask: "Type the English for *in silvā*."
        answer: ["in the forest", "in a forest"]
        explain: "..."

      - check: tap                    # tap a word in the sentence
        ask: "Tap the word that says where."
        latin: "Nauta in īnsulā habitat."
        answer: "īnsulā"              # or a list: any of them is right
        explain: "..."

  - kind: reading
    title: The story
    screens:                          # optional pages before the story
      - page: "Read it in the Reader, then come back."
    stories: [actium]                 # Reader slugs (readings/*.yaml). A student
                                      # moves on once every question is answered.
                                      # Publishing the lesson opens its stories to
                                      # students even if the story isn't published.

  - kind: exit                        # no help, no "new one": answers saved and scored
    title: Exit ticket
    screens:
      - check: choice
        ...
      - check: written                # read by the teacher; never scored
        ask: "Translate: ..."
        model: "..."                  # shown to the teacher only
```

Vocabulary pages are made from `vocab.yaml`: five words to a page (with the
teacher's recordings), then a check on each (Latin → English; a miss brings
English → Latin). Add a week's words to `vocab.yaml` first.

Every lesson needs an exit ticket. `tests/test_modules.py` loads every file
here and walks it through.
