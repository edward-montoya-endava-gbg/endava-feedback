---
name: cds-feedback
description: Use when drafting Endava CDS feedback in English from raw evidence, grade hierarchy, and job descriptions. Collect missing evidence with clarifying questions, map feedback to CDS categories, and support both light mode and promotion mode without inventing facts.
---

# CDS Feedback

## Overview

This skill helps draft formal CDS feedback in English using only provided evidence, the CDS category model, the grade hierarchy, and the copied local job descriptions.

It accepts raw evidence in English, Spanish, or a mix of both, but the final output must be in English.

Current discipline coverage in this skill is limited to `development`.

It supports two modes:
- `light`: concise platform-ready feedback with a couple of short paragraphs per category
- `promotion`: feedback for the next grade only, using the next-grade job description as the source of truth and the CDS categories as the reporting structure

## Workflow

### 1. Collect Required Inputs

Always capture:
- person name, if available
- discipline
- current grade
- mode: `light` or `promotion`
- discipline or job description variant, if known
- raw feedback already written by the manager or reviewer
- examples of concrete situations, outcomes, and behaviors

If any of the above is missing, ask concise clarifying questions before drafting.

Before proceeding, confirm that the discipline is supported.
- Supported now: `development`
- If the user asks for another discipline, stop and explain that this skill currently has only development job descriptions loaded.

### 2. Load References

Use these references before drafting:
- `references/grade-hierarchy-reference.md`
- `references/cds-categories-reference.md`
- `references/feedback-sample-structure-reference.md`
- `references/job-descriptions-index-reference.md`
- `references/bilingual-input-reference.md`

In `promotion` mode, also load:
- `references/job-description-promotion-evaluation-reference.md`

Then use the copied job description file or files under `references/development/` that match the current role best.

If the discipline is not `development`, do not draft feedback from analogy. Ask the user either to provide the correct discipline job descriptions or to extend the skill first.

### 3. Build an Evidence Matrix

For every CDS category and subcategory:
- identify explicit evidence already provided
- map evidence to current-grade expectations
- in promotion mode, map evidence to the next grade only
- identify missing evidence, unclear claims, and contradictory signals

In `promotion` mode specifically:
- start from the next-grade job description, not from the CDS categories
- identify the core next-grade expectations first
- map evidence to those expectations
- only then organize the conclusions under CDS platform categories

Do not invent evidence, examples, impact, metrics, or stakeholder reactions.

If evidence is weak or missing, ask targeted follow-up questions using `assets/evidence-capture-question-template.md`.

Follow-up questions must be evidence-gap-driven:
- detect what the user already provided, regardless of formatting template
- ask only for missing or ambiguous evidence
- do not ask category questions that are already sufficiently evidenced
- do not depend on any single raw-feedback form layout

### 4. Draft Feedback

For both modes:
- stay coherent with the current grade and the relevant job description
- cover all relevant CDS categories from the platform
- include strengths and improvement opportunities
- keep claims grounded in the provided examples
- normalize source-relative phrasing into neutral third-person wording suitable for platform feedback
- write formal, platform-ready English

For `light` mode:
- produce a couple of short paragraphs per category
- include opportunities or next steps where applicable
- use `assets/light-mode-feedback-template.md`

For `promotion` mode:
- compare against the next grade only
- use the hierarchy in `references/grade-hierarchy-reference.md`
- use the next-grade job description as the source of truth for readiness
- use CDS categories as the output structure, not the scoring model
- treat the 70% threshold as a qualitative judgment based on how much of the next-grade job description is evidenced
- if the person is `SC`, state that `SC` is the highest available grade in this skill and do not evaluate against a higher grade
- use `assets/promotion-mode-feedback-template.md`

### 5. Validate Before Final Output

Check that the output:
- does not contain invented evidence
- reflects the correct current grade
- uses the correct next grade in promotion mode
- surfaces gaps and opportunities in both modes
- remains consistent with the copied job description(s)

## Rules

- Ask clarifying questions instead of guessing.
- Prefer concrete evidence over generic praise.
- Keep feedback balanced: strengths plus growth areas.
- If a category lacks evidence, say so and ask for more detail.
- Rewrite source-relative references such as `your team`, `during your leave`, or similar wording into neutral third-person phrasing.
- Prefer formulations like `during the team lead's medical leave` or `during a period of leadership coverage`, depending on what the evidence safely supports.
- Do not treat the CDS workbook as a checklist; use it as a guide plus the job description.
- The CDS workbook is cumulative across grades; higher grades retain lower-grade expectations.
- In promotion mode, assess fit for the next grade only, not multiple grades ahead.
- In promotion mode, the next-grade job description is the primary evaluation reference.
- In promotion mode, CDS categories are for presenting the feedback, not for determining readiness by themselves.
- Accept raw input in Spanish, English, or mixed language, but produce the final feedback in English.
- Translate meaning faithfully; do not embellish during translation.
- Drive follow-up questions from missing evidence, not from a fixed form template.
- Use `N/A` only when a category is genuinely not applicable to the available context or role.
- Do not use `N/A` when the category is applicable but the evidence is missing or weak; in that case state that evidence is limited or ask for more detail.
- Do not use development job descriptions to assess other disciplines.
- If the discipline is unsupported, refuse the assessment politely and explain what is missing.

## Common Patterns

### Sparse Raw Feedback

If the user provides short bullet points only:
- first confirm the discipline is `development`
- ask for one or two concrete examples per category
- ask about scope, autonomy, influence, and outcomes
- ask about gaps if promotion mode is requested

### Rich Raw Feedback

If the user provides a large pasted block with ratings, bullets, free text, or mixed languages:
- extract all usable evidence first
- identify only the missing categories or missing next-grade expectations
- ask the minimum number of follow-up questions needed to close the most important gaps
- avoid repeating information already present in the input

### Mixed-Language Input

If the input mixes Spanish and English:
- keep the evidence as provided for interpretation
- translate only when drafting the final English feedback
- ask clarifying questions if a phrase is too ambiguous to map safely

### Unsupported Discipline

If the requested discipline is not covered by the local references:
- explain that the current skill only includes `development`
- do not infer expectations from another discipline
- ask the user to provide the relevant discipline job descriptions or extend the skill with that discipline

### Mixed Evidence

If evidence is strong in some categories and weak in others:
- write the strong categories confidently
- explicitly flag the weak categories as partial or insufficiently evidenced
- include concrete improvement opportunities

### Not Applicable Categories

If a platform category is genuinely not applicable in the current feedback context:
- mark it as `N/A`
- keep the explanation brief and factual
- do not force generic filler content

If the category is applicable but under-evidenced:
- do not mark it as `N/A`
- state that the evidence is limited or ask for clarification

### Promotion Requests at `SC`

If current grade is `SC`:
- explain that `SC` is the highest available grade in this skill
- do not create a next-grade promotion assessment
- still provide strengths and opportunities if requested

### Promotion Assessments Below `SC`

When promotion mode is requested for `JT` through `CL`:
- identify the next-grade job description first
- extract the most important next-grade expectations
- evaluate evidence against those expectations
- avoid turning CDS subcategories into a mechanical checklist

## Resources

- `references/grade-hierarchy-reference.md`: grade order, next-grade logic, promotion threshold, and grade summaries
- `references/cds-categories-reference.md`: CDS categories, subcategories, and workbook descriptions by grade
- `references/feedback-sample-structure-reference.md`: structure inferred from the sample CDS PDF
- `references/job-descriptions-index-reference.md`: copied job descriptions by supported discipline and when to use them
- `references/job-description-promotion-evaluation-reference.md`: how to use next-grade job descriptions as the source of truth in promotion mode
- `references/bilingual-input-reference.md`: how to handle Spanish/English mixed raw evidence while keeping the final output in English
- `assets/evidence-capture-question-template.md`: follow-up questions to collect missing evidence
- `assets/light-mode-feedback-template.md`: concise category-by-category output template
- `assets/promotion-mode-feedback-template.md`: next-grade evaluation template grounded in the next-grade job description
