# 16. For P10

**P10 has not been started.** It needs the owner's word.

## What P10 finds

- P00 to P09 are in `main`. The database stands at migration 0026.
- A person may be limited to single facilities. **Every new address is closed to these people until it says `facility=True`.** Every new table with a facility must be named in `tenancy.BY_FACILITY` or `BY_PARENT` and get its policy in a migration; two tests fail otherwise.
- Every new address with an identifier joins the sweep across organizations by itself.
- Background work follows `document_worker.py` and `meter_watch.py`: the table is the queue, one piece of work is one transaction, a lease ends, and `stopping.Stop` ends the process.
- A new receiver of notices needs a function in `notice_sink.SINKS`, a value in the table's rule and the written decision of the owner.
- Refusals for odd input come from one place. New services must call `plain_refusals(app)`.

## What P10 must not assume

1. That unusual use is detected. It is not.
2. That a real meter was ever connected, or that any figure of the monitoring pages comes from a factory.
3. That TLS was tested beyond one computer.
4. That old readings are deleted or backed up.
5. That P01 is solved.

## Good first steps, if the owner agrees

| Step | Why |
|---|---|
| Name a pilot factory | Closes more open points than any further program |
| Replace the exposed keys, protect `main` | Opens gate G00-B |
| Decide who receives messages | The rest of the way is built |
| Ask the factory for machine states or a production plan | The only promising way to better detection ([04](04_ANOMALY_EXPERIMENTS.md)) |

The documents of P09, [23](../p09/23_PHASE_P10_HANDOFF.md), stay valid where this page does not say otherwise.
