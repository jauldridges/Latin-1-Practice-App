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
teacher: Magister Sullivan             # how the lesson names the teacher ("email it to ...")
plan: false                           # optional: no "how a self-paced lesson works" screen
group: Unit 2 review                  # optional: listed under this heading on the Lessons tab,
order: 3                              #  in this order (lessons on one day otherwise go by name)
goal: "You will be able to ..."       # the slides' Goal for the Day: on the first screen
intro: "One or two sentences on the student's home-screen card."

sections:                             # in order; kinds: vocab, learn, reading, exit
  - kind: vocab
    title: New words
    minutes: 8                        # about how long: on the plan screen
    do: "What the student does in this step, and how."   # the box on its first screen
    why: "Why this step: one line."                         # (do has a default per kind)
    words: week_of_nov_30             # every word that week in vocab.yaml,
    # words: [cum, sine, "in (+ abl.)"]   # or these headwords (vocab.yaml `latin:`)
    examples:                         # optional, from the vocabulary slides
      prīnceps: {la: "Augustus est prīnceps Rōmae.", en_ex: "Augustus is the first citizen of Rome.",
                 from: "prince, principal; Spanish príncipe"}
    screens: [...]                    # optional: checks after the words (derivatives, say)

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

      - check: choice                 # an English word from the Latin: the word big,
        ask: "What does **urban** probably mean?"   #  the Latin a small reminder under it
        focus: "urban"
        show: "Latin you know: *urbs*, “city”"
        options: [...]

      - check: type                   # typed; macrons and capitals don't matter
        ask: "Type the English for *in silvā*."
        answer: ["in the forest", "in a forest"]
        explain: "..."

      - check: match                  # match each left item to one on the right
        lead: "Think about it: ..."   # optional heading above any check
        ask: "Match each tense to what it means."
        pairs: [["Past tense", "Happened before now"], ["Present tense", "Happens now"]]
        explain: "..."                # (the right-hand items are shuffled per student)

      - page: |                       # a page that reveals more on "Show me"
          The introduction.
        show_button: "Show me the quote"
        reveal:                       # Latin, then its English beside it, then a note
          - la: "Aurea prīma ... / ... colēbat."     # " / " is a line break
            en: "First came the golden age..."
            source: "Ovid, *Metamorphōsēs* 1.89–90"
          - text: "Look at the last word..."

      - check: choice                 # NLE style: "the underlined word"
        ask: "What does the underlined word mean?"
        latin: "Fīlia agricolae equum spectat.  (spectat = looks at)"   # a bracket at the
        underline: "agricolae"        #  end is an English hint, shown plain; underline: is
        options: [...]                #  the word(s) to underline (needed if ask says so)

      - page: |                       # a picture above the text, and a box
          ## 1. Where the Gods Came From
          **1.** First came Caelus...

          > **Why it matters:** Romans told it to explain...
        image: comics/comic-01-first-gods.png   # static/modules/...; until the file is
                                                #  there, the page shows only its text

      - check: tap                    # tap a word in the sentence
        ask: "Tap the word that says where."
        latin: "Nauta in īnsulā habitat."
        answer: "īnsulā"              # or a list: any of them is right
        explain: "..."

  - kind: reading
    title: The story
    screens:                          # optional pages before the story
      - page: "Read it in the Reader, then come back."
    stories: [actium]                 # Reader slugs (readings/*.yaml), read right in
                                      # the lesson: one sentence per screen, words
                                      # tappable for their glosses as in the Reader,
                                      # each question just after the last sentence it
                                      # `look`s at. A written question shows the
                                      # story's model answer to compare with.
                                      # With `en:` on the story's sentences (a model
                                      # translation): a Core sentence gets a box beside
                                      # it to translate into, then the model to compare
                                      # with; any other shows its English 5 s in.

  - kind: exit                        # no help, no "new one": answers saved and scored
    title: Exit ticket
    screens:
      - check: choice
        ...
      - check: written                # read by the teacher; never scored
        ask: "Translate: ..."
        model: "..."                  # our model answer: the teacher's, and the student's
                                      #  once the whole exit ticket is in
        also: ["...", "..."]          # other versions a student might write (never flagged)
        flag: ["...", "..."]          # what Google Translate / an AI gives: an answer that
                                      #  is nearly one of these, and clearly closer to it than
                                      #  to ours, is flagged (modules.machine_match). The
                                      #  teacher can paste more on the lesson's page.
        tells: ["therefore", "thus"]  # words a Latin I student wouldn't reach for: with
                                      #  one of these, a looser match is flagged
```

Every lesson opens with two screens before step 1, made from the file: the
greeting (Salvēte, discipulī meī!) and the goal; then the plan (each step,
what to do, about how long) and how a self-paced lesson works (on your own,
at your own pace; a miss brings the answer and a new question; the exit
ticket has no help; at the end of class, screenshot Show my progress and
email it). Each step's first screen has a "Step 2 of 5" box with `do` and
`why`; each question has a grey line saying how to answer it.

New words are made from `vocab.yaml` (plus `examples:`): a screen for each
word, showing its dictionary entry (and 🔊 if recorded); on **Show me** the
meaning slides in, then the example sentence 2.5 s later, then the words
that come from it 3.5 s after that, then the Next button. Five words, then a
check on each of those five (Latin → English; a miss brings English → Latin);
then the next five. Add a week's words to `vocab.yaml` first.

In a story, a Core sentence (`core: true`) can't be skipped: the student
writes a translation first. A blank box, "idk", keyboard-mashing or the Latin
copied back gets "No, seriously, try your best to write a translation..."
(`modules.real_attempt`: mostly English words, some from the story's glosses
or model; spelling doesn't matter). Each question on the story shows the
sentences it asks about, for reference: the Latin, and under it the
student's own translation (a Core sentence) or the model English.

After the last exit-ticket answer comes one more screen: every answer beside
the right one (✓ or ✗) with its `lead` and `explain`, and each written answer
beside the model. (On the exit ticket `explain` shows only there.) The
answers are saved by then, and the lesson already counts as finished.

A flagged answer is saved (no second try), the student is told it was
flagged, and it shows on their progress page and the teacher's. Keep flags
to longer, harder sentences: on a four-word sentence a student's honest
version can match a machine's.

Publishing: Publish now, or **Publish automatically at** a date and time
(school time) on Teacher dashboard → Self-paced lessons. Recordings: each
lesson's **Record it** page lists every page and every Latin sentence in a
check; students get a 🔊 Listen button on what's recorded. Editing a page's
text asks for a new recording.

A worked example is a page with a `reveal:`: the question in the page text,
then each step as a `text:` piece, then the answer as a `la:`/`en:` pair, with
`show_button: Show me how` (the Unit 2 Review lessons open with three).

Every lesson needs an exit ticket. `tests/test_modules.py` loads every file
here and walks it through.
