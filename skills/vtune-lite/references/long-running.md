# Long-running applications

Use this procedure when the application has no option that makes it end, such as an iteration count or a duration (see
"Run" in [SKILL.md](../SKILL.md)). An application that does not end on its own (a server, a training loop) is profiled
in a named session, which works in every kind of run (on Windows, only while the application keeps calling the GPU
runtime).

Follow the four steps below in order: start the run, stop the session, wait until the results are written, and only
then end the application. Ending the application earlier can lose the results.

The commands are for Linux and assume that you stay in the directory of the start command. For a remote host, or for
Windows, where an idle application does not see the stop, see [remote-and-windows.md](remote-and-windows.md).

## 1. Start the run

Each shell command you run starts a new shell, so detach the run from it with `nohup` and keep the pid in a file:

```sh
nohup vtune-lite --session prof1 <flags> --result-dir "$PWD/vtl_srv_1" ./server > vtl_srv_1.log 2>&1 < /dev/null &
echo $! > vtl_srv_1.pid
```

- A session name can contain only letters and digits.
- `--start-paused` starts the application with profiling paused, and a later `vtune-lite --resume prof1` resumes it. Use
  the two to leave the application's start-up out of the results.

## 2. Stop the session

Once the application has run through the part you want to see, stop the session:

```sh
vtune-lite --stop prof1
```

- `--stop` asks the run to write and close its files. It returns at once, and the application keeps running.
- Wait for the files before you end the application. This holds for `-k` and `--stall-sampling` runs too: vtune-lite
  needs data that the application writes only after `--stop`.

## 3. Wait for the results

Every session run needs the result wait; a `-k` or `--stall-sampling` run needs the metrics wait as well.

**The result wait.** Each process that sees the stop logs two messages:

- The flush message, `Flush profile data as the session is stopped (process <pid>)`, when it sees the stop.
- The close message, `Result files are closed (process <pid>)`, once it has written its trace, its reports and, on
  Linux, its `-q` metrics.

Wait up to two minutes until, in three consecutive checks, every process that logged a flush message has logged its
close message:

```sh
closed=0
for i in $(seq 120); do
  ok=0
  pids=$(grep -ao 'session is stopped (process [0-9]*' vtl_srv_1.log | grep -o '[0-9]*$')
  if [ -n "$pids" ]; then
    ok=1
    for p in $(printf '%s\n' "$pids"); do grep -aqF "Result files are closed (process $p)" vtl_srv_1.log || ok=0; done
    for t in vtl_srv_1/*/chrome_trace.json; do   # a trace being written does not end with ]}
      [ -s "$t" ] || continue
      tail -c 8 "$t" | tr -d '\r\n ' | grep -q ']}$' || ok=0
    done
  fi
  if [ $ok = 1 ]; then closed=$((closed + 1)); else closed=0; fi
  [ $closed -ge 3 ] && break
  sleep 1
done
[ $closed -ge 3 ] || echo "results not written"
```

The loop pairs each flush message with the same process's close message by pid, so a process that never saw the stop
(one that exited before it, or a helper started after it) does not count. It uses `grep -o` because messages of
processes that write at the same time can share a line, and asks for three checks in a row because a process can see the
stop after another has closed its files. Across the hosts of an MPI run, it assumes that no two ranks have the same pid.
It reads only `vtl_srv_1.log`, so a program whose stderr goes elsewhere (a launcher script that redirects it) is not
waited for, beyond the check that every non-empty trace ends with `]` and `}`.

**The metrics wait.** In a `-k` or `--stall-sampling` run, wait up to two minutes until vtune-lite has written the
metrics:

```sh
for i in $(seq 120); do grep -q 'Post-processing metric data is complete' vtl_srv_1.log && break; sleep 1; done
grep -q 'Post-processing metric data is complete' vtl_srv_1.log || echo "metrics not written"
```

- vtune-lite logs this message also when the counter run failed and wrote no metrics. Check afterwards that the CSV has
  rows ("Check the run first" in [SKILL.md](../SKILL.md)).
- If the log says `Post-processing metric data is complete.` but also
  `Timed out waiting for child process(es) to flush profile data`, the metrics may be incomplete.
- Each wait ends within a few seconds of the results being written. Writing them takes longer if more data was collected
  before the stop; two minutes is a generous limit chosen for this skill, not a vtune-lite setting. If a wait prints
  "results not written" or "metrics not written", it timed out. Run it again if the result files are still growing
  (compare two `ls -lR vtl_srv_1` listings). If they are not, the results are incomplete: end the application, and read
  the log before you repeat the run.
- If the application ended before the stop (it finished or crashed), no process logs a flush message, and the result
  wait always prints "results not written". If the `app_pids` lookup in step 4 lists nothing, the application has ended:
  a trace that ends with `]` and `}` is complete, and so is a report whose tables have rows.
- Each wait can take up to two minutes. If your shell tool ends commands after a time limit (say, two minutes), raise it
  for these commands, or run each wait in a command of its own.

## 4. End the application

After the waits, end the application:

```sh
pid=$(cat vtl_srv_1.pid)
app_pids() { grep -lszxF "VTUNE_LITE_ResultDirectory=$PWD/vtl_srv_1" /proc/[0-9]*/environ | cut -d/ -f3; }
kill $(app_pids) 2>/dev/null
for i in $(seq 60); do [ -z "$(app_pids)" ] && ! kill -0 $pid 2>/dev/null && break; sleep 1; done
if [ -n "$(app_pids)" ]; then echo "application still running"
elif kill -0 $pid 2>/dev/null; then echo "vtune-lite still running"; fi
```

- The end step is the same for every kind of run on Linux. `app_pids` lists the application's processes by the result
  directory in their environment, so it also finds a program that a launcher script started.
  - In a `-k` or `--stall-sampling` run, or with `--capture-assembly`, vtune-lite is the application's parent, and it
    exits once the application has ended.
  - In any other run, vtune-lite has replaced itself with the application, and `$pid` is one of these processes.
- If the end step prints "application still running" or "vtune-lite still running", force the kill before the next run:
  replace the `kill` line (line 3) with `kill -KILL $(app_pids) $pid 2>/dev/null` and run the block again. A program
  that is left on the GPU can make the next counter run fail as if another run were using the GPU.
- Read the results only after the end step has finished.
- On Windows, vtune-lite is always the application's parent, so end the application, not vtune-lite (see
  [remote-and-windows.md](remote-and-windows.md)).
