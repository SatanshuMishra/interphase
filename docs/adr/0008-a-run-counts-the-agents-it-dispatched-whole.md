# A run counts the agents it dispatched, whole, from their own transcripts

Status: accepted

Supersedes ADR-0002.

An interphase run's spend is the main session's messages between its first and last event, plus every message of each scout or spec-reviewer agent the run dispatched, read from that agent's own transcript by the agent id the hook recorded at dispatch, whatever the time each message was sent. An interphase agent the run did not dispatch is never counted, and a dispatched agent whose transcript cannot be found makes the run's cost unknown rather than lower. We chose this over counting every interphase agent in the run's sessions within its time window, which charged one run with another's agents in a shared session and lost a background reviewer's messages sent after the run's last event.
