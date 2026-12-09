# Practice Exam Trainer

A command-line app that quizzes you one question at a time and grades each answer as soon as you submit it. The feedback shows which points you earned and which you missed. Hints and explanations are available on demand, so you can work through questions you don't yet understand.

## Contents

- `exam_app.py`: the app
- `flashcards.csv`: vocabulary definitions used for definition questions
- `results.csv`: created automatically after your first graded answer. It logs every answer.

## Requirements

- Python 3.8 or newer
- No third-party packages. The app uses only the standard library.

Check your version with:

```bash
python3 --version
```

## Setup

Put `exam_app.py` and `flashcards.csv` in the same folder. The app looks for `flashcards.csv` next to the script, not in your current working directory.

```
practice_app/
├── exam_app.py
└── flashcards.csv
```

## Running the app

From that folder:

```bash
python3 exam_app.py
```

You will see a short introduction, then the first question.

On Windows, use `python` instead of `python3`.

## Commands

Commands start with a backslash (`\`), which is rare in normal writing, so it will not clash with your answer text. Commands are never included in your answer.

| Command | When to use it | What it does |
|---|---|---|
| `\hint` | While answering (before you submit) | Shows a hint for every numbered point in the question. |
| `\hint-N` | While answering | Shows the hint for point N only, for example `\hint-3`. |
| `\more-N` | After feedback | Shows a full explanation of point N, whether you earned it or missed it. |
| `\override-N` | After feedback | Flips point N between earned and missed, then recalculates the score. |
| `\override-score X` | After feedback | Sets the question's total score to X (from 0 up to the maximum). Works for all question types. |
| `\review-N` | After a set is complete | Replays question N from the set: your answer, the score, and the points. |
| `\review` | After a set is complete | Shows the list of questions in the set again. |
| `\more-N` (in review) | After `\review-N` | Explains point N of the question you last replayed. |
| `\quit` | Any time | Ends the session and shows the summary. |
| Enter (blank line) | While answering | Submits your answer. |
| Enter (blank line) | After feedback | Moves to the next question. |
| Enter (blank line) | After a set summary | Continues to the next set. |

Hints point you toward the answer without giving it. Explanations are shown only after you submit, so you can see what each point is asking for.

Hints and explanations are free. Using them does not reduce your score.

## Overriding the grader

The grader is not always right. After feedback, you can correct a result, and the app records the change.

- **Flip one point:** `\override-N` toggles point N. If the grader missed a point you deserve, type `\override-2` to mark it earned. Typing it again marks it missed. The score is recalculated from the points.
- **Set the total:** `\override-score 7` sets the score to 7 directly, which is useful for definitions and for partial credit the rubric does not capture. Enter a value from 0 to the question's maximum.

Feedback shows `[edited by you]` next to the score once you make a change. A flip clears any total you set earlier, so the score returns to the points.

Overrides apply until you press Enter for the next question. Changes are saved to `results.csv` right away and are reflected in the set and session summaries.

## Answering questions

1. Read the question. The header shows the question type and its maximum points.
2. Type your answer. You can write over several lines, and you can use `\hint` or `\hint-N` at any point before you submit.
3. Press **Enter on a blank line** to submit.
4. Read the feedback. It appears immediately.
5. Optionally, type `\more-N` to learn more about a numbered point. You can use it as many times as you like.
6. Press **Enter** on a blank line to move to the next question.

### Example: short answer with hints and explanations

```
----------------------------------------------------------------------
[1] SHORT ANSWER (10 pts)
What are ecosystem services, and what are the four main types?

Your answer (\hint for hints, blank line to submit):
\hint-2
Ecosystem services are benefits people get from nature. The four types are supporting, provisioning, regulating, and cultural.

Hint for point 2: Think about the goods humans take from ecosystems.

Score: 7.5 / 10 (75%), PARTIAL CREDIT

Points earned:
  (1) - 2.5  Supporting services
  (3) - 2.5  Regulating services
  (4) - 2.5  Cultural services
Points missed:
  (2) - 2.5  Provisioning services

Type \more-N to learn more about any numbered point, or press Enter for the next question.
\more-2

Point 2: Provisioning services (2.5 pts)
Provisioning services are the products people obtain from nature, such as food (including fish and seafood), fresh water, timber, fiber, and medicines.

```

Point numbers come from the order of the rubric, so the same point always has the same number within a question.

## Question types

Each block of six questions contains three short answers, two definitions, and one long answer, in random order.

| Type | Points | What it tests | Hints and explanations |
|---|---|---|---|
| Short answer | 10 | Concept-based questions from the review questions | Yes |
| Definition | 5 | Recall of a vocabulary term from `flashcards.csv` | No (the reference definition is shown after grading) |
| Long answer | 20 | Multi-part comparison or explanation questions | Yes |

Short answers appear most often, so the app emphasizes them.

## Understanding the feedback

### Verdicts

| Verdict | Score |
|---|---|
| FULL CREDIT | 90% or more of the points |
| PARTIAL CREDIT | 50% to 89% |
| INSUFFICIENT | Below 50% |

### Short and long answers

Feedback lists every numbered point, split into two groups:

- **Points earned:** points your answer covered, with the points each is worth.
- **Points missed:** points your answer did not cover. Use `\more-N` to see what each one means.

If your total would exceed the maximum, the app notes that the extra points do not count.

### Definitions

Definitions are graded by keyword coverage:

- **Key words you used:** important words from the reference definition that appeared in your answer.
- **Key words to add:** important words you did not use.
- **Reference:** the full definition, so you can compare.

You receive full credit when your answer contains about 60% of the key words.

## Results log

After every graded answer, the app appends a row to `results.csv`:

| Column | Meaning |
|---|---|
| `timestamp` | Date and time of the answer |
| `type` | `sa`, `def`, or `la` |
| `question` | The question or term (truncated to 80 characters for long questions) |
| `score` | Points earned |
| `max` | Maximum points |
| `verdict` | FULL CREDIT, PARTIAL CREDIT, or INSUFFICIENT |

The log reflects overrides. If you change a score, the row is updated.

The file accumulates across sessions. Open it in any spreadsheet program to track your progress. Delete it to start over.

## Set and session summaries

Questions come in sets of six. When you finish a set, the app shows a summary for that set: the number of questions answered and the average percentage for each type. The set summary includes any overrides you made.

When you quit with `\quit`, the app shows the same summary for every question you answered in the session.

### Reviewing a set

After the summary, the app lists the six questions in the set with their scores and waits for you. It does not start the next set until you press Enter, so you can read the results at your own pace. While you wait:

- `\review-N` replays question N: the question text, your answer, the score, and the points earned and missed. Review is read-only, so overrides are available only right after you submit an answer.
- `\more-N` explains point N of the question you last replayed with `\review-N`. The app names the question so you can confirm which one it is.
- `\review` shows the list again.
- Enter continues to the next set.
- `\quit` ends the session.

You can replay as many questions as you like before continuing.

## Troubleshooting

| Problem | Solution |
|---|---|
| `flashcards.csv not found` | Move `flashcards.csv` into the same folder as `exam_app.py`. |
| `python3: command not found` | Install Python 3, or on Windows use `python` instead of `python3`. |
| Your answer was submitted too early | The app submits on a blank line. Avoid pressing Enter twice while writing. |
| `\more-N` says it is not available | `\more-N` works only after you submit an answer. Use `\hint-N` before you submit. |
| An override did not change the score | `\override-N` changes points, and the score follows them. Use `\override-score X` to set the total directly. |
| `There is no point N in this question` | Check the numbers shown in the question's hints or feedback. Each question has its own numbering. |
| Feedback marks a correct answer as missing a point | The app looks for specific words and phrases. Rephrase the answer using the key term, or compare with the explanation from `\more-N`. |

## Limitations

- **Grading is pattern matching, not a language model.** The app looks for the points and phrases in its rubric. It can miss a correct answer that uses different wording, and it can give credit to an answer that mentions a term without explaining it. Use the feedback as a guide, and compare your answer with the explanations when they disagree.
- **Definitions use keyword coverage.** A correct definition in your own words may score lower than one that reuses the reference wording.
- **Long-answer questions are few.** The bank has four long-answer questions, so they repeat more often.

## Editing questions

Short and long answer questions are stored in the `SA` and `LA` lists in `exam_app.py`. Each question has:

- `q`: the question text
- `max`: the maximum points
- `concepts`: a list of rubric points

Each rubric point is a tuple of five values: `(label, points, regex, hint, more)`.

- `label` is the text shown in feedback.
- `points` is the value of the point.
- `regex` is matched against your lowercased answer.
- `hint` is shown by `\hint` and must not give the answer.
- `more` is shown by `\more-N` after grading.

Definitions are read from `flashcards.csv` each time you start the app, so editing that file updates the definition questions.
