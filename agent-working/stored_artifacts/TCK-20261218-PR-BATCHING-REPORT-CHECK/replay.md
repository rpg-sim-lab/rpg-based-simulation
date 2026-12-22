---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261218-PR-BATCHING-REPORT-CHECK
artifact_type: evidence
tags: [ai, delivery, governance]
---
# AC2 replay

Read-only `gh api` over PRs merged in the 9 days before the newest merge, using the real `track_of` and `is_game_code` (script: `replay.py` here). A PR is flagged when another no-code PR on its track merged in the 24 h before it, and neither declared `Standalone:`.

**#1161** (rpg track, tickets and monitoring only): flagged, because #1164 (no code, rpg) merged within the 24 h before. **#1165** (testing track, tests, tickets and monitoring): flagged, because #1160 (no code, testing) merged within the 24 h before.

Known limit: the replay cannot see whether each was the only open PR on its track when it merged, so a flag is a prompt, not a verdict.

| PR | merged | branch | game code | track | flagged | why |
|---|---|---|---|---|---|---|
| #1116 | 2026-12-13T03:19:56Z | simq-combined-reanchor | False | None | unknown | no track |
| #1115 | 2026-12-13T04:09:02Z | testing-gate-goal-variety | False | testing | pass | track testing, none in 24 h before |
| #1114 | 2026-12-13T04:27:27Z | agent-working-bookkeeping-checks-report-only | False | agent-working | pass | track agent-working, none in 24 h before |
| #1117 | 2026-12-13T04:37:26Z | testing-v9-known-entry | False | testing | flag | prior no-code on testing: #1115 |
| #1118 | 2026-12-13T12:13:41Z | agent-working-seat-cost-measurement | False | agent-working | flag | prior no-code on agent-working: #1114 |
| #1119 | 2026-12-14T01:59:03Z | agent-working-seat-cards | False | agent-working | flag | prior no-code on agent-working: #1114, #1118 |
| #1123 | 2026-12-14T02:24:27Z | day-night-hit-wake | True | None | NA | game code |
| #1122 | 2026-12-14T03:18:43Z | testing-scenario-staging-helpers | False | testing | flag | prior no-code on testing: #1115, #1117 |
| #1120 | 2026-12-14T04:15:54Z | agent-working-seat-context-check | False | agent-working | flag | prior no-code on agent-working: #1114, #1118, #1119 |
| #1121 | 2026-12-14T06:13:53Z | agent-working-seat-notes | False | agent-working | flag | prior no-code on agent-working: #1118, #1119, #1120 |
| #1124 | 2026-12-14T06:30:31Z | rpg-measure-stage-on-actions | False | rpg | pass | track rpg, none in 24 h before |
| #1125 | 2026-12-14T07:03:14Z | rpg-simq-reanchor-after-day-night | False | rpg | flag | prior no-code on rpg: #1124 |
| #1126 | 2026-12-14T07:59:24Z | agent-working-merge-readiness | False | agent-working | flag | prior no-code on agent-working: #1118, #1119, #1120, #1121 |
| #1127 | 2026-12-14T08:25:16Z | rpg-combat-vanishes-is-a-hunting-finding | True | None | NA | game code |
| #1128 | 2026-12-14T08:33:27Z | rpg-faction-no-score-behaviour | True | None | NA | game code |
| #1129 | 2026-12-14T08:49:27Z | agent-working-registry-resync | False | agent-working | flag | prior no-code on agent-working: #1118, #1119, #1120, #1121, #1126 |
| #1130 | 2026-12-14T09:06:21Z | rpg-planner-tickets-13 | False | rpg | flag | prior no-code on rpg: #1124, #1125 |
| #1131 | 2026-12-14T10:25:00Z | rpg-simq-offset-distinct-trajectories | True | None | NA | game code |
| #1132 | 2026-12-14T12:30:28Z | rpg-planner-tickets-14 | True | None | NA | game code |
| #1134 | 2026-12-14T15:24:08Z | rpg-simq-min-events-flip | False | rpg | flag | prior no-code on rpg: #1124, #1125, #1130 |
| #1133 | 2026-12-15T01:47:50Z | rpg-engage-pair-never-lands | True | None | NA | game code |
| #1136 | 2026-12-15T10:32:13Z | testing-slow-known-reds-three-rpg | False | testing | pass | track testing, none in 24 h before |
| #1137 | 2026-12-15T14:54:00Z | agent-working-token-usage-later-lines | False | agent-working | pass | track agent-working, none in 24 h before |
| #1138 | 2026-12-15T15:40:48Z | lead-board-eighth-pass | False | lead | pass | track lead, none in 24 h before |
| #1139 | 2026-12-15T16:16:00Z | rpg-held-pursuit-redecided | True | None | NA | game code |
| #1143 | 2026-12-15T23:42:56Z | rpg-defeat-corpus-reseed | False | rpg | pass | track rpg, none in 24 h before |
| #1140 | 2026-12-15T23:43:14Z | rpg-trace-five-simq-cells | False | rpg | flag | prior no-code on rpg: #1143 |
| #1141 | 2026-12-16T01:33:00Z | rpg-ubuntu-item8-stage-8a0-defaults-stated | True | None | NA | game code |
| #1142 | 2026-12-16T06:08:25Z | rpg-bravery-quartile-pinned-kernel | False | rpg | flag | prior no-code on rpg: #1143, #1140 |
| #1144 | 2026-12-16T08:25:39Z | lead-u24-rules-quickfix-cite | False | lead | flag | prior no-code on lead: #1138 |
| #1145 | 2026-12-16T09:56:56Z | agent-working-merge-tools-followups | False | agent-working | flag | prior no-code on agent-working: #1137 |
| #1147 | 2026-12-16T13:45:39Z | agent-working-pr-body-simq-coverage | False | agent-working | flag | prior no-code on agent-working: #1137, #1145 |
| #1148 | 2026-12-16T15:08:11Z | evidence/simq-held-rows-reanchor-kit | False | rpg | flag | prior no-code on rpg: #1143, #1140, #1142 |
| #1146 | 2026-12-16T15:50:49Z | rpg-ubuntu-item8-stage-8c-dead-death-readers | True | None | NA | game code |
| #1151 | 2026-12-17T04:55:06Z | rpg-held-move-mode-overwrite | True | None | NA | game code |
| #1149 | 2026-12-17T05:22:16Z | agent-working-retro-main-test-hermetic | False | agent-working | flag | prior no-code on agent-working: #1145, #1147 |
| #1153 | 2026-12-17T06:55:16Z | rpg-held-move-no-end | True | None | NA | game code |
| #1150 | 2026-12-17T06:55:51Z | agent-working-seat-start-context | False | agent-working | flag | prior no-code on agent-working: #1145, #1147, #1149 |
| #1152 | 2026-12-17T06:56:45Z | agent-working-retro-real-corpus-tests | False | agent-working | flag | prior no-code on agent-working: #1145, #1147, #1149, #1150 |
| #1155 | 2026-12-17T08:33:45Z | agent-working-claude-md-shorter | False | agent-working | flag | prior no-code on agent-working: #1145, #1147, #1149, #1150, #1152 |
| #1156 | 2026-12-17T08:59:35Z | testing-name-switch-probe | False | testing | pass | track testing, none in 24 h before |
| #1157 | 2026-12-17T09:19:04Z | rpg-planner-town-defence-tickets | True | None | NA | game code |
| #1154 | 2026-12-17T09:56:20Z | rpg-places-s3-leads-without-coords | True | None | NA | game code |
| #1158 | 2026-12-17T13:54:51Z | rpg-m1-item6-r1-home-range | True | None | NA | game code |
| #1162 | 2026-12-17T14:43:45Z | agent-working-closure-record-layers | False | agent-working | flag | prior no-code on agent-working: #1149, #1150, #1152, #1155 |
| #1159 | 2026-12-18T08:31:50Z | agent-working-architecture-review-design-fit | False | agent-working | flag | prior no-code on agent-working: #1155, #1162 |
| #1163 | 2026-12-18T09:00:25Z | agent-working-context-session-reliability | False | agent-working | flag | prior no-code on agent-working: #1162, #1159 |
| #1164 | 2026-12-18T10:05:05Z | rpg-planner-m1-slimming-roadmap | False | rpg | pass | track rpg, none in 24 h before |
| #1161 | 2026-12-18T10:08:32Z | rpg-planner-filings-after-1157 | False | rpg | flag | prior no-code on rpg: #1164 |
| #1160 | 2026-12-18T10:31:17Z | testing-name-switch-shapes | False | testing | pass | track testing, none in 24 h before |
| #1165 | 2026-12-18T10:48:57Z | testing-state-digest-single-member | False | testing | flag | prior no-code on testing: #1160 |
| #1168 | 2026-12-18T13:40:10Z | agent-working-search-wider-history | False | agent-working | pass | own Standalone: |
| #1167 | 2026-12-18T15:12:11Z | testing-ci-skip-no-code-and-draft | False | testing | flag | prior no-code on testing: #1160, #1165 |
| #1169 | 2026-12-18T15:16:24Z | agent-working-registry-cache-report-readers | False | agent-working | flag | prior no-code on agent-working: #1159, #1163 |
| #1170 | 2026-12-19T03:09:42Z | rpg-m1-item6-r2-eats-own-kind | True | None | NA | game code |
| #1171 | 2026-12-19T05:36:57Z | agent-working-registry-untrack-code | False | agent-working | flag | prior no-code on agent-working: #1159, #1163, #1169 |
| #1172 | 2026-12-20T03:21:37Z | rpg-m1-power-bands | True | None | NA | game code |
| #1166 | 2026-12-20T03:21:52Z | testing-behaviour-kit-runner | False | testing | pass | track testing, none in 24 h before |
| #1173 | 2026-12-20T04:50:43Z | agent-working-retro-followups | False | agent-working | flag | prior no-code on agent-working: #1171 |
| #1174 | 2026-12-20T05:21:33Z | testing-m1-disclosure-probe | False | testing | flag | prior no-code on testing: #1166 |
| #1175 | 2026-12-20T09:27:27Z | testing-static-health-complexipy | False | testing | flag | prior no-code on testing: #1166, #1174 |
| #1177 | 2026-12-20T10:20:45Z | testing-kit-job-template | False | testing | flag | prior no-code on testing: #1166, #1174, #1175 |
| #1178 | 2026-12-20T12:43:08Z | testing-perf-calibrate-input | False | testing | flag | prior no-code on testing: #1166, #1174, #1175, #1177 |
| #1176 | 2026-12-20T12:43:26Z | rpg-people-taboo-any-people | True | None | NA | game code |
| #1179 | 2026-12-20T13:02:39Z | rpg-planner-filings-after-1164 | True | None | NA | game code |
| #1181 | 2026-12-20T15:21:10Z | agent-working-pr-render-filed | False | agent-working | flag | prior no-code on agent-working: #1173 |
| #1180 | 2026-12-20T17:23:46Z | testing-behaviour-kit-tests-stage | False | testing | flag | prior no-code on testing: #1166, #1174, #1175, #1177, #1178 |
| #1182 | 2026-12-20T17:24:31Z | testing-ruff-rows-numbers | False | testing | flag | prior no-code on testing: #1166, #1174, #1175, #1177, #1178, #1180 |
| #1183 | 2026-12-20T17:34:00Z | rpg-midrun-spawn-senses-check | True | None | NA | game code |
| #1184 | 2026-12-21T01:06:38Z | agent-working-seat-comms-host-queue-port | False | agent-working | flag | prior no-code on agent-working: #1173, #1181 |
| #1186 | 2026-12-21T01:07:02Z | testing-known-reds-routing-cognition | False | testing | flag | prior no-code on testing: #1166, #1174, #1175, #1177, #1178, #1180, #1182 |
| #1185 | 2026-12-21T02:02:56Z | rpg-ubuntu-r3a-hero-privilege-removals | True | None | NA | game code |
| #1187 | 2026-12-21T02:47:05Z | rpg-simq-nightly | False | rpg | pass | track rpg, none in 24 h before |
| #1188 | 2026-12-21T04:46:58Z | agent-working-hook-search-reminder | False | agent-working | flag | prior no-code on agent-working: #1173, #1181, #1184 |
| #1189 | 2026-12-21T06:25:07Z | agent-working-mechanism-views-not-committed | False | agent-working | flag | prior no-code on agent-working: #1181, #1184, #1188 |
| #1190 | 2026-12-21T07:38:22Z | aw-planner-ubuntu-resume | False | agent-working | flag | prior no-code on agent-working: #1181, #1184, #1188, #1189 |
| #1191 | 2026-12-21T07:57:21Z | agent-working-closed-plans-historical | False | agent-working | flag | prior no-code on agent-working: #1181, #1184, #1188, #1189, #1190 |
| #1192 | 2026-12-21T13:35:35Z | rpg-cause-record | True | None | NA | game code |
| #1194 | 2026-12-21T17:50:02Z | agent-working-dependabot-alerts-vite-filelock-website | False | agent-working | flag | prior no-code on agent-working: #1184, #1188, #1189, #1190, #1191 |
| #1202 | 2026-12-21T23:49:09Z | agent-working-seat-comms-host-queue-c3-go-live | False | agent-working | flag | prior no-code on agent-working: #1184, #1188, #1189, #1190, #1191, #1194 |
