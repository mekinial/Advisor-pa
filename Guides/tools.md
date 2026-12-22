# Commands (one page)

Run from the PA folder as `./pa <tool> ...` (Windows PowerShell: `.\pa.cmd <tool> ...`). Look here first; open a script
only to change it. `<name>` = client name in quotes. Check this page still matches: `./pa tools_check`.

## Clients
| What | Command |
|---|---|
| A client's policies | `client_policies "<name>"` · `--household` `--all` `--plan "<words>"` `--funds` `--contact` `--json` · `client_policies --list "<plan words>"` |
| Families treated as one | `households show "<name>"` · `list` · `scan` · `confirm "<name>" "<name>" --handler "<name>"` · `reject` · `unsure` |
| Their FIC sheets | `fic setup` · `master "<link>"` · `example "<link>"` · `folder "<link>"` · `check <file>` · `find "<name>"` · `add "<name>" "<link>"` · `new "<name>" <out.json>` · `--blank` |
| Policies file from saved FPMS lists | `fpms_import --columns` · `fpms_import` (dry run) · `--go` · `--book "<copy.xlsx>"` |
| Pipeline row | `pipeline_update "<name>" --stage "<stage>" --next "<what>" --next-date YYYY-MM-DD --note "<text>"` · `--no-contact` |
| Claims, servicing, new cases | `cases list` · `show <id>` · `due` · `open "<name>" claim "<title>" --item "client: <document>"` · `got <id>` · `chased <id>` · `submitted <id>` · `ask <id>` · `note` · `close` · `post` |
| Contact number checks | `number_check shared` · `next` · `result "<name>" ok` · `flags` |

## Messages (drafts only)
| What | Command |
|---|---|
| To message list | `todo_list open` · `done <n or name>` · `skip` · `undo` · `add "<name>" "<what>" --date YYYY-MM-DD --draft "<text>"` · `redraft "<name>" "<text>"` · `replied` · `answered` · `paid` · `away "<name>" --until YYYY-MM-DD` · `nudges` · `recheck` · `checked` |
| Build or post the day's list | `daily_reminders --dry` (preview) · `--prepare` · `--telegram` · `--refresh` |
| Check drafts before posting | `draft_check --day YYYY-MM-DD` · `--all` · `--log <job>` |
| WhatsApp notes per person | `wa_notes show "<name>"` · `add` · `known` · `list` · `untracked` · `nochat` · `seen` · `intros` · `existing` · `groups` · `group-of` · `group-add` · `group-remove` |
| WhatsApp checks | `wa_check since` · `start` · `done` · `whatsapp_scan run` · `test` · `where` |
| Who waits on a reply | `waiting` · `waiting --brief` |
| Free meeting times | `slots` |
| Intros for transferred clients | `top_intros` |
| What was really sent, to learn from | `draft_learn log "<name>" "<text>"` · `report` · `stats` |
| Writing samples | `voice samples` |

## Reports and lookups
| What | Command |
|---|---|
| Report to PDF, then look at the pages | `make_pdf "<file.md>" --client "<name>" --kind "<type>"` · `pdf_pages "<file.pdf>"` |
| Product documents | `library_search search "<words>"` · `plans` · `index` |
| Overdue premium rules per plan | `premium_rules` (used by daily_reminders) |
| Voice note to text | `transcribe "<file>"` |

## Telegram, jobs, computer
| What | Command |
|---|---|
| Post to HQ | `telegram_post <topic> "<text>" --file "<path>"` · `--ask "<yes>/<no>"` · `--clear` · `--button` |
| Background job | `run_job start <agent> "<task>"` · `list` · `show <id>` · `--connectors` · `--no-connectors` · `--chrome` |
| Status board | `hq_status start <agent> "<what>"` · `done` · `needs` · `show` · `away on` |
| Telegram line | `line status` · `start` · `stop` · `restart` · `telegram_watchdog --check-login` |
| Set up the HQ group (once) | `hq_setup --check` |
| Did the jobs run? | `health_check` · `--only brief` · `--json` |
| Backup to another drive | `backup` · `--status` · `--test` |
| Copy files to Drive | `drive_sync` · `--status` |
| Computer | `pc status` · `screenshot` · `open "<path>"` |
| New kit version | `kit_update` |

## Weekly
| What | Command |
|---|---|
| Week ahead | `week_ahead --telegram` · `--meetings-file "<path>"` |
| How the PA did | `pa_report` |
| Meetings without notes | `notes_due check "<date/name/when>"` · `asked` |
| Performance Tracker (optional) | `tracker_week --json` · `--mark YYYY-MM-DD` · `--week-ending` · `tracker_api check` · `token` · `tools` · `call` |

Used by other scripts or hooks, not run by hand: `hq`, `pa_config`, `office_log`, `tg_line_hooks`, `tg_stuck_alert`.
