# Self-paced lessons: context for planning

This is for a planning chat. It describes the self-paced lesson feature
of the Latin I practice app as it stands on Thursday December 3, so the
chat can help plan a review week out of these lessons. A Claude Code
session on the app's repository then turns the plan into lesson files.
The chat writes plans and drafts. It doesn't change the app.

## The class

- Latin I at Libertas Academy: about 89 students in four sections
  (Blocks 3, 4, 5 and 7). Every block is 50 minutes.
- Students work on school Chromebooks, in class and at home.
- **Privacy.** The app stores a student ID number and nothing else that
  identifies a person: no names, no emails. Students sign in with their
  ID and a 4-digit PIN. Plans must never need a student's name in the
  app.
- **Words.** Never say "mastery" to a student; the app's words are
  *solid*, *shaky* and *not yet*. Use American spelling ("practice").
  Write dates for people to read as "Monday December 7".
- The teacher is Magister Sullivan, and that is how lessons name him.
- The National Latin Exam (Introduction to Latin / Latin I) is March 8–12.

### Where the course is (grammar, from the scope and sequence)

| Week of | Grammar |
|---|---|
| Sep 7 – Sep 28 | Cases (nominative, accusative); 1st and 2nd declension; *sum*; adjectives and agreement; the infinitive; vocative; imperative; conjunctions |
| Oct 12 – Oct 19 | Genitive (possession; the genitive of the whole) |
| Oct 26 | Dative (indirect object; special verbs; dative of possession) |
| Nov 2 | 3rd declension, masculine and feminine |
| Nov 9 | 3rd declension neuters and i-stems; 3rd and 4th conjugation present; telling conjugations apart |
| Nov 16 | Ablative: 1st, 2nd and 3rd declension; prepositions with the ablative and the accusative; *in* + ablative vs. *in* + accusative |
| Nov 30 | Ablative of place where and place from which; imperfect tense (meaning, aspect, -ba-); future in -bi- (1st and 2nd conjugation). The 3rd and 4th conjugation future (-a-/-ē-) was shown but isn't required. |
| Dec 7 | Imperfect and future of *sum* (Monday December 7); then the Unit 2 review (Tuesday and Wednesday, the Unit 2 Check-up and Review lessons) and the Unit 2 exam |
| not yet taught | Ablative of manner, time when, time within which |
| Jan 4 on | Principal parts and the perfect system |

Unit 2 is the weeks of October 19 to November 30. Its words can be drilled
on their own: Vocabulary → What to practice → **Unit 2 words**.

## What a self-paced lesson is

A day's class rebuilt as screens a student clicks through alone. It was
first built for a day the teacher was out (Monday November 30, the
imperfect tense) and for students catching up on a missed lesson. Each
lesson is one file. Once published, a lesson is open to every student,
and they find it under a **Lessons** tab and on their home screen.

### What a student goes through

1. **Greeting:** "Salvēte, discipulī meī!", then the **goal for the
   day**, then **Next**.
2. **The plan:** each step of the lesson with about how many minutes it
   takes, and a short note on how a self-paced lesson works:
   - on your own, at your own pace
   - a miss shows the answer and then a new question
   - the exit ticket has no help
   - at the end of class, share your progress
3. **The steps, in order.** Each step opens with its own screen ("Step 3
   of 5"): what to do and why. A bar along the top shows every step and
   where the student is.
4. **One thing per screen.** Each question says in a grey line how to
   answer it ("Tap the right answer.").
5. **A miss outside the exit ticket:** the right answer and one line of
   why, then a new question like it. If they miss that one too, they see
   the explanation and move on.
6. **Show my progress** is on every screen. It opens a page the student
   screenshots and emails to the teacher. The page shows:
   - their ID and the lesson
   - each step: done, started or not started
   - first-try results, and how many of the story's Core sentences they
     translated
   - the exit ticket's written answers
   - the time, and a 6-character code worked out from all of the above,
     so an edited screenshot shows the wrong code (the teacher's page
     shows the right one)

   The page explains how to take a Chromebook screenshot and email it.
   This is how the day gets graded.

### The kinds of step

- **New words (vocab):**
  - One screen per word, built from the app's vocabulary list: the
    dictionary entry, then on **Show me** its meaning, an example
    sentence, and English and Spanish words that come from it. Each piece
    slides in a few seconds after the last, so there's time to read.
  - After every five words, one question on each of those five (Latin to
    English; after a miss, English to Latin).
  - Extra questions can follow, such as working out what an English
    derivative means. On those, the English word is big and the Latin
    root is a small reminder under it.
- **Learn (grammar):**
  - The slides, rebuilt as pages. Short markdown: headings, bold,
    *Latin*, lists and tables.
  - A page can reveal a Latin passage, then its English beside it, then a
    note, one piece at a time.
  - Checks for understanding, which start easy and get harder.
- **The story (reading):** a story from the app's Reader, read inside the
  lesson, one sentence per screen.
  - Tap any word to see its gloss. Words new in the story are underlined.
  - **Core sentences** (the packet's red-box sentences): a box to the
    right for the student's own translation. They can't skip it. A blank,
    "idk", keyboard-mashing or the Latin copied back gets: "No, seriously,
    try your best to write a translation. If you click on the words it
    tells you what they mean. If you try it, you can learn it. You can't
    learn if you don't try."
  - After a real try, they compare their translation with a model
    translation. Nothing is marked.
  - **Other sentences:** read it, and the model English comes in after 5
    seconds.
  - Each comprehension question comes right after the last sentence it
    asks about. It shows that sentence's Latin, with the student's own
    translation (or the model English) under it for reference.
- **Exit ticket:** no help and no second tries. Each answer is saved as it
  is sent.
  - Written translations are checked against machine translation: an
    answer that is nearly word for word what Google Translate or an AI
    gives is **flagged**. The student is told, and the flag shows on both
    progress pages.
  - After the last answer, a screen shows every answer beside the right
    one (✓ or ✗), and each written answer beside a model.

### Check types

- **choice:** tap one option. Options are shuffled per student.
- **type:** type the answer. Macrons and capitals don't matter; a near
  miss gets "Close: check your spelling".
- **tap:** tap a word in a Latin sentence.
- **match:** match each item on the left to one on the right ("Past
  tense" → "Happened before now").
- **written:** free text. Never scored automatically. Outside the exit
  ticket, the student then compares theirs with a model.

Any check can have:
- a **lead** heading above it ("Think about it: How does our language
  capture time?")
- a Latin or English line to show
- a one-line **explain** after a miss
- its own **again** question for after a miss

### What the teacher does

- **Publish now**, or **publish automatically** at a date and time
  (Teacher dashboard → Self-paced lessons).
- **Record audio** for every page and every Latin sentence on the
  lesson's **Record it** page. Students get a 🔊 Listen button on whatever
  is recorded. Changing a page's text asks for a new recording.
- **Each lesson's page:** every student's results with the same codes,
  their written answers, and flags. The teacher can paste in more machine
  translations to flag.

## Monday November 30, as built (a model for new lessons)

"The imperfect tense: Augustus takes power." Goal: "You will be able to
read and write Latin sentences with verbs in the **imperfect tense**."

| Step | Minutes | What's in it |
|---|---|---|
| 1. Do Now: vocab review | 5 | A question on every word in the packet's Do Now (meaning and what kind of word), each with its own "new one" for a miss |
| 2. New words | 8 | 9 words, one screen each with the reveal; a check after each group of five; then 4 derivative questions |
| 3. The imperfect tense | 12 | Ovid's Golden Age (intro, then Latin, then English, then a note); "how does our language capture time?" (match tenses to meanings; six "what tense is *I ate / I eat / I was eating*..." questions); a recap table ("there is more than one way to express every tense"); match ongoing vs. simple past; then spot it, build it, translate it |
| 4. The story | 12 | Background page, a "how to read the story" page, then *Fābula dē Augustō* (11 sentences, 5 of them Core, 7 questions) |
| 5. Exit ticket | 5 | Spot the imperfect; write a Latin sentence; translate two sentences (with machine-translation flags); one question on the story |

On top of the 42 minutes: about 3 to sign in and 5 at the end to send
the progress screenshot. A one-page sub plan and a board slide went with
it.

## What the teacher asked for in the run-through

These were his notes; new lessons should follow them.

- Say at every step what they're doing, how, and (when it helps) why.
- One thing per screen: each step starts on its own screen, and each new
  word gets its own screen.
- Pieces of information come in one at a time, not too fast to read.
- Ask in context: a question about an ending sits in a full sentence,
  not a bare word.
- The Do Now asks about **every** word in the packet's Do Now.
- Build up to an idea before naming it. Tense came first ("How does our
  language capture time?"), then aspect.
- When students write a Latin form, give them the English it means
  ("…so it means 'he was carrying'").
- Read stories inside the lesson, never in a new tab.
- Core sentences need a real translation. Students compare theirs with a
  model rather than being marked.
- After the exit ticket, show students their answers beside the right
  ones.
- On derivative questions, make the English word much bigger than the
  Latin root.
- Students may not have the class packet, so a lesson must work with
  everything in the app.

## What's in the app to build from

### Stories (the Reader)

| Story | Week of | Sentences | Core sentences | Questions |
|---|---|---|---|---|
| *Fābula dē Cincinnātō* | Oct 12 | 20 | none marked | 17 |
| *Fābula dē Deīs Prīmīs* | Oct 19 | 20 | none marked | 10 |
| *Fābula dē Līberīs Iovis* | Oct 19 | 18 | none marked | 10 |
| *Fābula dē Cerere et Prōserpinā* | Oct 19 | 18 | none marked | 9 |
| *Fābula dē Cornēliā* | Oct 26 | 20 | 7, 9, 10, 13, 16 | 10 |
| *Fābula dē Cornēliā et Fīliīs* | Oct 26 | 13 | 2, 5, 6, 8, 10 | 9 |
| *Fābula dē Patriciīs et Plēbēiīs* | Oct 26 | 17 | 4, 5, 10, 13, 15 | 9 |
| *Fābula dē Gracchīs* | Oct 26 | 18 | 5, 6, 8, 12, 13 | 9 |
| *Fābula dē Mariō* | Nov 2 | 14 | 4, 5, 8, 10, 12 | 9 |
| *Fābula dē Sullā* | Nov 2 | 15 | 4, 7, 10, 11, 13 | 9 |
| *Fābula dē Pompeiō* | Nov 2 | 14 | 3, 5, 8, 11, 13 | 8 |
| *Fābula dē Cicerōne* | Nov 2 | 16 | 3, 6, 10, 12, 13 | 8 |
| *Fābula dē Caesare* | Nov 9 | 15 | 5, 8, 10, 12, 14 | 8 |
| *Fābula dē Īdibus Mārtiīs* | Nov 9 | 15 | 4, 6, 8, 10, 13 | 8 |
| *Fābula dē Octāviō* | Nov 9 | 16 | 2, 5, 6, 8, 12 | 8 |
| *Fābula dē Antōniō et Octāviō* | Nov 16 | 9 | 2, 3, 6 | 6 |
| *Fābula dē Antōniō et Cleopātrā* | Nov 16 | 9 | 1, 3, 7 | 5 |
| *Fābula dē Actiō* | Nov 16 | 8 | 1, 4, 7 | 5 |
| *Fābula dē Alexandrīā* | Nov 16 | 20 | 3, 5, 9, 12, 13 | 8 |
| *Fābula dē Augustō* | Nov 30 | 11 | 1, 2, 3, 8, 9 | 7 |

**Important:** only *Fābula dē Augustō* has a model English translation
for each sentence. Without one, a story still works in a lesson (one
sentence per screen, tap for glosses, its questions), but:
- there's no translation box on Core sentences
- no English comes in on the other sentences
- question references show the Latin only

To use an older story with translation boxes, someone has to supply a
model translation of every sentence, ideally the class slides' wording.
The planning chat can draft them for the teacher to check.

A story can also be cut down: a lesson can't take part of a story yet,
but a shorter copy can be made as its own story.

### Vocabulary

The app's word list has these weeks (the number of words): Aug 24 (10),
Aug 31 (15), Sep 8 (12), Sep 14 (14), Sep 21 (15), Sep 28 (15), Oct 12
(1), Oct 19 (16), Oct 26 (16), Nov 2 (15), Nov 9 (14), Nov 16 (19), Nov 30
(17). Each word has its dictionary entry and meanings. Some have an
example sentence and derivatives (Monday's nine have both, from the
slides).

A **New words** step makes the full one-screen-per-word reveal for every
word it lists, which is long for review. For a review, plain checks in a
grammar step (choice or type, one per word, in a sentence where possible)
are quicker. Or ask the code session for a "review words" step that skips
the reveal.

### The rest of the app (for a review week's other days)

- **Vocabulary drill:** spaced repetition; students rate how well they
  knew each word.
- **Grammar practice:** questions tagged to each grammar point.
- **DI mode:** a step-by-step first-declension course.
- **The Reader:** every story above, with questions.
- **Practice NLE:** past exam questions.
- **Games**, **grammar badges** ("Steps"), **goals and deadlines /
  homework**, and **proctored quizzes**.

## What the engine can't do yet

The code session can build any of these if the plan needs them.

- **No branching.** Every student sees the same screens in the same
  order. The only difference is the "new one" after a miss. Nothing like
  "skip ahead if you got these right" or "extra practice if you missed
  three."
- **No assigning to sections or students.** A published lesson is open to
  everyone. Several can be published at once: the home screen shows the
  newest unfinished one, and the Lessons tab lists them all.
- **No partial stories** (see above). A **New words** step always uses the
  full reveal.
- **No timer** on a screen or a lesson.
- **Images** go in through the code session (a file plus `image:` on a
  page). **Audio** is recorded by the teacher in the app.
- **Every lesson needs an exit ticket**, at least one check.
- **Written answers are never scored** by the app. Choice, type, tap and
  match are.

## What to hand back

For each day of the review week:

1. **Date, title, goal** (one sentence the student reads first), and
   whether the teacher is there or a sub is.
2. **Steps in order**, each with minutes, a `do` line (what the student
   does, and how) and a `why` line. Keep the total at about 42 minutes in
   a 50-minute block.
3. **Every screen:**
   - pages in short markdown
   - checks with their type, the question, the options and the answer
   - a one-line explain, and an "again" question where a miss should
     bring a different question
4. **Stories:** which one, and any model translations it needs.
5. **Exit ticket:** questions with answers. For each translation, give:
   - a model answer
   - a few honest student versions
   - what Google Translate or an AI would give
   - "tell" words a Latin I student wouldn't use ("therefore", "thus",
     "emperor")
6. Anything that needs a new feature, marked as such.

The file format is below, so a draft can be written straight into it.

## The lesson file format

One YAML file per lesson in `modules/`, named `YYYY-MM-DD-short-name.yaml`.

```yaml
slug: 2026-12-07-review-ablative      # in the URL; never change it once students have started
title: "Review: the ablative"
date: 2026-12-07                      # the class day
week: 2026-12-07                      # Monday of that week
source: "Week 16 review packet"
teacher: Magister Sullivan
goal: "You will be able to ..."       # on the first screen
intro: "One or two sentences on the student's home-screen card."

sections:                             # in order; kinds: vocab, learn, reading, exit
  - kind: vocab
    title: New words
    minutes: 8
    do: "What the student does in this step, and how."
    why: "Why this step: one line."
    words: week_of_nov_30             # every word that week, or a list of headwords:
    # words: [prīnceps, imperium, urbs]
    examples:                         # optional
      prīnceps: {la: "Augustus est prīnceps Rōmae.", en_ex: "Augustus is the first citizen of Rome.",
                 from: "prince, principal; Spanish príncipe"}
    screens: [...]                    # optional checks after the words

  - kind: learn
    title: The ablative of place
    minutes: 12
    do: "..."
    why: "..."
    screens:
      - page: |
          ## A heading
          A paragraph with **bold** and *Latin in italics*.

          - a list
          - of points

          | | One | More than one |
          |---|---|---|
          | 1st | *-ā* | *-īs* |

      - page: |                       # a page that reveals more on "Show me"
          The introduction.
        show_button: "Show me the quote"
        reveal:
          - la: "Aurea prīma ... / ... colēbat."     # " / " is a line break
            en: "First came the golden age..."
            source: "Ovid, *Metamorphōsēs* 1.89–90"
          - text: "**Notice:** ..."

      - check: choice
        lead: "Think about it: ..."   # optional heading
        ask: "Which word is in the ablative?"
        latin: "Puella in silvā ambulat."     # shown in italics (or show: for English)
        options: ["silvā", "Puella", "ambulat"]
        answer: "silvā"
        explain: "*silvā* ends in **-ā** after *in*: ablative."
        again:                        # the new question after a miss (same keys)
          ask: "..."
          latin: "..."
          options: [...]
          answer: "..."
          explain: "..."

      - check: choice                 # an English derivative: the word big, the Latin small
        ask: "Hartford is an **urban** area. What does *urban* probably mean?"
        focus: "urban"
        show: "Latin you know: *urbs*, “city”"
        options: ["having to do with a city", "having to do with farms", "very old"]
        answer: "having to do with a city"

      - check: type                   # macrons and capitals don't matter
        ask: "Type the English for *in silvā*."
        answer: ["in the forest", "in a forest"]

      - check: tap
        ask: "Tap the word that says where."
        latin: "Nauta in īnsulā habitat."
        answer: "īnsulā"

      - check: match
        ask: "Match each tense to what it means."
        pairs: [["Past tense", "Happened before now"], ["Present tense", "Happens now"]]

      - check: written                # outside the exit ticket: compared with the model
        ask: "In your own words: ..."
        model: "..."

  - kind: reading
    title: The story
    minutes: 12
    screens:                          # optional pages before the story
      - page: "## Before you read ..."
    stories: [augustus]               # Reader stories, read inside the lesson

  - kind: exit
    title: Exit ticket
    minutes: 5
    screens:
      - check: choice
        ask: "..."
        options: [...]
        answer: "..."
      - check: written
        ask: "Translate: *Poētae prīncipem laudābant.*"
        model: "The poets were praising the princeps."
        also: ["The poets used to praise the princeps."]     # honest versions: never flagged
        flag: ["The poets praised the emperor."]             # machine translations
        tells: ["emperor"]
```

A story's sentences, in its own file in `readings/`:

```yaml
  - n: 1
    core: true                        # a red-box sentence: the student translates it
    text: "Ōlim duo cōnsulēs urbem Rōmam regēbant, et populus Rōmānus cōnsulēs creābat."
    en: "Long ago two consuls used to rule the city of Rome, and the Roman people used to elect the consuls."
    new:                              # underlined: new in this story
      creābat: "from creō: elect"
    words:                            # every other word, so anything can be tapped
      Ōlim: "once, long ago"
```

Questions on a story name the sentences that answer them (`look: [1]`)
and are multiple choice or written with a model answer.
