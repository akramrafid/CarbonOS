# 02. Why it was wrong

| Fault | Cause | How the cause was shown |
|---|---|---|
| Unusual use not found | With missing readings: complete hours only. In factories: normal operation changes by 50 % within hours, and one load curve does not say why | Sixteen methods with hindsight thresholds; the best finds half ([04](04_ANOMALY_EXPERIMENTS.md)) |
| Slow phone view | The largest element was a paragraph that waited for the third round of requests: page, script of the view, figures. The hint for the script stood in a component that is itself loaded late, and the build lists only what the page names directly | Trace of all requests and of the build's own list |
| Everybody sees every facility | The database knew organizations only. Facility access was an open decision of the owner, and the owner has now decided | Review of the policies |
| No timer | Left out on purpose in P09, because the messages to people were not decided | [P09, 14](../p09/14_INCIDENTS.md) |
| HTTPS claim | The state "built" and the state "tested" shared one cell of a table | Search of the tests: every one used `http://` |
| No retention | An open decision of the owner | P09, 22, condition 10 |
| Process hangs | Python runs a signal handler between two steps of the main program. `threading.Event.set()` needs a lock which `wait()` may hold at that instant: the program waits for itself | The stack of the hanging process; the old version hung again at once under many signals |
| Internal errors with odd characters | The database driver refuses a null character with an error that nobody translated. For broken Unicode the framework repeats the input in its refusal and cannot write it | Seen in the log of the failing request |
| Slow report | The new rule reads fourteen weeks more, and it ran inside the request for the figures | Profile: the readings were loaded and judged twice |
| Tests that noticed nothing | They checked the good way and not the refusal next to it | Each planted error by itself |

Common to several of them: **something was claimed because the code existed, and not because a test had run it.** The acceptance table ([13](13_ACCEPTANCE_MATRIX.md)) therefore names the test or the measurement for every line.
