# MiniPLE course notes

Spinelli introduced the final project on **November 16, 2026**. It calls for a controlled experiment on a language model of about **146.5 million parameters** using **one RTX 3090 with 24 GB of memory**. The materials include starter code, a frozen tokenizer and validation set, reference scores, and two checkpoints with the same architecture pretrained on 3 and 50 billion tokens. [Classroom project](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details) · [Course slides](../miniple-challenge/presentation/MiniPLE_Challenge.pdf) · [Official repository](https://github.com/spindro/miniple-challenge)

## Team form and deadlines

Siria Sannino posted the team and track form on **November 26**. The first two team members must provide their full names, student IDs, and university email addresses. The third and fourth member fields are optional. If the team chooses a name, include it in the report. The form asks for one of the six tracks and allows optional notes. The November 26 announcement, updated on November 30, sets the team and track selection deadline at **December 2, 2026, at 23:59 Italian time**. Sannino also posted a reminder on November 30. [Teams and track form](https://forms.gle/wosPgqXseHpdaHsA9) · [Classroom stream](https://classroom.google.com/c/MjUzNzI0NDc4MjNa)

The **oral presentations** are scheduled for **December 14, 17, 18, and 23, 2026**. The presentation and the team's explanation of its work count toward the grade. The **report and code** are due **December 29, 2026**. [Classroom announcements and exam dates](https://classroom.google.com/c/MjUzNzI0NDc4MjNa)

The team confirmed its Track E registration and acceptance of the Modal A10G for this project. The published schedule lists the group as entry 4 in the **17 December, 16:00–19:00** session. That time is the session window. [Course presentation roster](https://docs.google.com/spreadsheets/d/1dOEmscPeH5CLTYdn_r71z-vE0Xj9QGYZ9vmF53f98KQ/edit?gid=134142656#gid=134142656)

## The six tracks

| Track | Goal and starting point |
|---|---|
| A · Quality at equal tokens | Start from random initialization and lower validation cross-entropy at the fixed 2,999,910,400-token budget. |
| B · Token efficiency | Start from random initialization and reach the reference validation threshold with fewer tokens. |
| C · Training speed | Start from random initialization and reach the same threshold faster on an RTX 3090. Timing includes validation and checkpoint saving. |
| D · Data mixtures | Start from random initialization and isolate a change in data mixture, selection, or order. The current brief asks teams to pick A, B, or C as the primary objective and report the benchmarks. |
| E · Instruction tuning | Start from the 50B checkpoint, implement supervised fine-tuning, and measure held-out instruction following and retention of base capabilities. |
| F · Italian model | Adapt the 50B checkpoint to Italian or document a separate run from scratch. Measure Italian quality and retention in English. |

[Official track briefs](https://github.com/spindro/miniple-challenge/blob/main/docs/TRACKS.md)

The protocol for B and C sets the threshold at **CE ≤ 3.0082439556717873** on the frozen validation set, using full-vocabulary next-token cross-entropy. Scheduled validations determine the first qualifying checkpoint. The introductory slides list the historical value **3.008161**. The parameter range is **131,846,415–161,145,617** and the B and C budget cap is the same as the exact A budget. [Current protocol](https://github.com/spindro/miniple-challenge/blob/main/docs/PROTOCOL.md) · [Introductory slides, pp. 4, 7–8](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details)

The course repository provides the prepared 3B corpus. For A and B, reuse the supplied control if all four training-stream SHA-256 hashes match and the other protocol conditions are met. C requires comparable measurement conditions, including the stopping rule. The introductory slide and current brief emphasize different metrics for D. The current brief asks teams to report the benchmarks and choose A, B, or C as their main objective. [Repository and data](https://github.com/spindro/miniple-challenge) · [Protocol](https://github.com/spindro/miniple-challenge/blob/main/docs/PROTOCOL.md) · [Introductory slides, p. 10](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details)

## Deliverables and resources

The proposal specifies a hypothesis, control, intervention, metric, correctness check, and stopping rule. Deliver reproducible code and commands, a report covering the ablation and limitations, logs and plots, a checkpoint with its hash, and a short demo. A controlled experiment can support an interpretable negative result. [Proposal template](https://github.com/spindro/miniple-challenge/blob/main/templates/PROPOSAL.md) · [Report template](https://github.com/spindro/miniple-challenge/blob/main/templates/REPORT.md) · [Deliverables](https://github.com/spindro/miniple-challenge/blob/main/docs/DELIVERABLES.md)

On November 23, Spinelli asked teams to run their final experiment on an RTX 3090 and suggested exploring Modal. Bastiani's Vast.ai guide covers rentals, SSH, VS Code, tmux, storage charges while an instance is stopped, and saving results. [Classroom project materials](https://classroom.google.com/c/MjUzNzI0NDc4MjNa/m/MjU1NzQ3MDkzMzha/details) · [Classroom stream](https://classroom.google.com/c/MjUzNzI0NDc4MjNa)
