# Building an IRC Server with AI Agents: A BDD→TDD Pipeline Experiment

## Abstract

This paper documents an experiment in AI-driven software development using a structured BDD→TDD pipeline. Over seven days, Claude Opus orchestrated and Claude Sonnet implemented a functional IRC server in Odin, a language unfamiliar to the language models. The pipeline comprised six stages per feature (Keyword TDD, Architecture, Contract, Implementation, Integration, Retrospective), delivering 3,300 lines of code across five features with 201 tests. The experiment tested three hypotheses: whether agents can write idiomatic code in unfamiliar languages (positive with constraints), whether a formal pipeline can be trustable to AI agents (validated for correctness, friction for diagnosis), and whether agents can produce meaningful knowledge graphs (positive). Key findings include the dominance of bug diagnosis as a cost driver (45% of tokens), the effectiveness of pre-feature audits in preventing entire bug classes, and the necessity of human intervention for distinguishing implementation bugs from test infrastructure bugs.

## Table of Contents

1. [The Experiment](01-experiment.md) — Motivation, scope, hypotheses, and constraints
2. [The Pipeline](02-methodology.md) — Six-stage methodology and design decisions
3. [Results](03-results.md) — Hypothesis verdicts, metrics, and cost analysis
4. [Lessons Learned](04-lessons.md) — 14 lessons across pipeline, economics, technical, and process domains
5. [Future: Parallel Agent Teams](05-evolution.md) — Four evolutionary paths toward concurrent multi-agent development

## Reading Guide

For practitioners interested in AI-assisted development, begin with [The Pipeline](02-methodology.md) and [Lessons Learned](04-lessons.md). Researchers evaluating agent capabilities should focus on [The Experiment](01-experiment.md) and [Results](03-results.md). Those designing multi-agent systems will find [Future: Parallel Agent Teams](05-evolution.md) most relevant.

The experiment is reproducible. All source code, test suites, agent logs, and human intervention records are preserved in the project repository.
