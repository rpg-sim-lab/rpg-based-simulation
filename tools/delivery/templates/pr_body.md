<!-- pr_body template. One H2 per section; the {{filler}} under each heading names what fills it (FILLERS in
     tools/delivery/pr_render.py). |lines=N caps each ticket's part of the section; ? drops a section that renders empty.
     Everything above Review notes comes from ticket content; a missing field renders "(none recorded)".
     Known gap lines render outside Verification's cap. -->
## Summary
{{summary|lines=2}}

## Problem
{{problem|lines=4}}

## Change
{{approach|lines=4}}

## Behaviour change
{{behaviour_change|lines=3}}

## SimQ coverage
{{simq_coverage}}

## Verification
{{verification|lines=3}}

## Revert path
{{revert_path|lines=2}}

{{governing_paths?}}

## Tickets
{{tickets_table}}

## Filed tickets
{{filed_tickets?}}

## Review notes
{{hand_filled}}

Closes: {{closes}}
