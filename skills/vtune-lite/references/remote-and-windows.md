# Remote GPU hosts and Windows

## A remote Linux host over ssh

Run vtune-lite on the host that has the GPU, and read the results there too: traces are large, and the numbers you
compute from them are small.

```sh
ssh -o BatchMode=yes gpuhost '. /opt/intel/oneapi/setvars.sh >/dev/null 2>&1; cd "/work/my app" &&
  vtune-lite -h -d -v --chrome-kernel-logging --output-format json --result-dir "$PWD/vtl_trace_1" ./app > vtl_trace_1.log 2>&1'
ssh -o BatchMode=yes gpuhost 'cd "/work/my app" && ls -la vtl_trace_1/*/ && head -40 vtl_trace_1/*/device_timing.txt'
```

- **Every ssh command starts a new shell.** Source `setvars.sh` and `cd` in the same command as vtune-lite. Use `.`,
  not `source`: ssh runs the command in the user's login shell, which may be `sh`, and `sh` has no `source`.
- **Send the output of `setvars.sh` to `/dev/null`**, or its banner will clutter the command output.
- **Put the remote command in single quotes, and each remote path in double quotes inside it.** The remote shell
  splits an unquoted path that contains a space. `~` is not expanded inside quotes: write `"$HOME/work"`, not
  `"~/work"`.
- **Use the full path to vtune-lite** (`<prefix>/bin/vtune-lite`, or the one in the build directory) unless
  `ssh host 'command -v vtune-lite'` finds it. A `PATH` set in `~/.profile`, or in `~/.bashrc` below its
  non-interactive guard (as in Ubuntu's default `~/.bashrc`), is not loaded for non-interactive ssh commands, and
  "command not found" then goes to the log, not to your terminal.
- **`-o BatchMode=yes`** makes a missing key fail at once, instead of hanging at an unseen password prompt.
- **Copy the results back** (`scp -r`) only to open a trace in a viewer.

To profile a long-running application over ssh, start it in the background in one ssh command and stop it from
another:

```sh
ssh -o BatchMode=yes gpuhost '. /opt/intel/oneapi/setvars.sh >/dev/null 2>&1; cd "/work/my app" &&
  { nohup vtune-lite --session prof1 <flags> --result-dir "$PWD/vtl_srv_1" ./server > vtl_srv_1.log 2>&1 < /dev/null &
    echo $! > vtl_srv_1.pid; }'
```

Then run the stop, the wait loops and the end step from [long-running.md](long-running.md) unchanged, in one ssh
command that may run for several minutes (see the time limit at the end of its step 3). A quoted heredoc (`<<'EOF'`)
passes them to the remote shell as they are, with no extra quoting:

```sh
ssh -o BatchMode=yes gpuhost 'cd "/work/my app" && bash -s' <<'EOF'
. /opt/intel/oneapi/setvars.sh >/dev/null 2>&1
vtune-lite --stop prof1
# the wait loops and the end step from long-running.md, unchanged
EOF
```

## Windows

- **The binary** is `vtune-lite.exe`, in the build directory or in `<prefix>\bin` of an install.
- **Set up oneAPI** with `setvars.bat` in `cmd`. Its environment lasts only for that `cmd`, so run vtune-lite in the
  same command.
- **The commands below are for `cmd.exe`**, the shell that an ssh session into Windows starts in by default. In Git
  Bash, which some agent clients use on Windows, their quoting breaks: write them to a `.cmd` file and run it with
  `cmd //c run.cmd` (the `//c` keeps Git Bash from turning `/c` into a path).
- **Use the full path to vtune-lite.** After a `cd`, a bare `vtune-lite.exe` is "not recognized" unless `<prefix>\bin`
  is on `PATH`.

In these examples the install is in `C:\vtl-install`:

```bat
cmd /c "call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" >nul && C:\vtl-install\bin\vtune-lite.exe --device-list"
mkdir C:\vtl
cmd /c "call "C:\Program Files (x86)\Intel\oneAPI\setvars.bat" >nul && cd /d C:\work && C:\vtl-install\bin\vtune-lite.exe -h -d -v --chrome-kernel-logging --output-format json --result-dir C:\vtl\trace1 app.exe > C:\vtl\trace1.log 2>&1"
dir /s C:\vtl\trace1
```

- **oneAPI's default location** is `C:\Program Files (x86)\Intel\oneAPI`; check that it exists.
- **From PowerShell**, put the text between the outer double quotes in single quotes instead
  (`cmd /c 'call "C:\...\setvars.bat" >nul && ...'`). PowerShell misparses nested double quotes otherwise.
- **Specify the application by path** (`app.exe` in the current directory, or `C:\Python312\python.exe`). vtune-lite
  does not search `PATH`, and a bare `python.exe` fails with "Failed to launch target application" (exit 1).
- **Profile the GPU process itself.** `--follow-child-process` works on Linux only. On Windows only the process that
  vtune-lite starts is profiled: `cmd.exe /c app.exe` profiles `cmd.exe` alone, and its reports have no rows.
- **Kernel names are not demangled** (`_ZTS6SmoothILi512EE` for `Smooth<512>`) in traces, reports, CSVs and
  `--stall-sampling` results. Substring filters (`--include-kernels`, `grep`) still match the readable part (`Smooth`).
- **Keep paths short, and quote paths that contain spaces.** Output paths must stay under `MAX_PATH` (260 characters);
  `C:\vtl\trace1` leaves room for the per-process directories and the file names below it.
- **Counter runs** (`-q`, `-k`, `--stall-sampling`) need no system setting (Windows has no `paranoid` sysctl). `-q`
  works from a standard account; `-k` and `--stall-sampling` have been checked from an elevated prompt only.
- **Do not run with administrator rights.** An ssh login to an administrator account is elevated (`whoami /groups`
  shows `High Mandatory Level`): tell the user, and ask for a standard account. If a counter run fails, first rule out
  the causes under "A counter run fails" in [SKILL.md](../SKILL.md). Only if none applies, ask the user to run that
  command from an elevated prompt, with a result directory your account can read (such as `C:\vtl\...`). The user then
  also stops and ends that run: `--stop` from another account does not reach it.
- **Windows' `timeout` only waits**; unlike Linux `timeout`, it cannot run a command with a time limit. Prefer a
  workload that exits on its own.
- **The Windows build** has no `--chrome-kmd-logging`, and MPI support is off by default: check the `build` block of
  `--print-options-schema`.
- **Session control** (`--session`, `--stop`) works; wait for the files as described in
  [long-running.md](long-running.md). Note that:
  - A process sees the stop only the next time it calls the GPU runtime, so stop the session while the application is
    busy on the GPU, or prefer a workload that ends on its own. An application that is idle after `--stop` (a server
    that waits for a request, for example) does not see the stop:
    - In a run with a `--chrome-*-logging` flag, the trace stays empty until the application calls the GPU runtime
      again (for a server, send it a request) and logs `Result files are closed`.
    - In a `-q` run, vtune-lite logs `Could not open the metric data file` instead of
      `Post-processing metric data is complete.`, and writes no metrics. The trace stays open too, so the result wait
      prints "results not written", unless the application calls the GPU runtime again; even then there are no metrics.
      Repeat the run.
    - In a `-k` run, vtune-lite logs `Post-processing metric data is complete.` soon after the stop, typically in under
      a second, but writes no metrics (the CSV stays empty). Repeat the run.
    - A `--stall-sampling` run keeps the samples taken before `--stop`, attributed to their kernels.
  - A run started over ssh can end when that ssh connection closes, and its trace is then empty. Keep that connection
    open until the results are written.
  - `--stop` reaches only runs of its own account in its own Windows session. With the standard OpenSSH server, all ssh
    connections of an account share one Windows session, so `--stop` from one ssh connection reaches a run started from
    another. It does not reach a run of another account, or one started at the console or in a remote desktop session:
    for any `--session` name it cannot find, it reports "Session ... is already stopped" (exit 0). Stop such a run from
    where it was started.
  - vtune-lite writes the `-q`, `-k` and `--stall-sampling` metrics at `--stop`, before it waits for the application.
    Before you end the application, wait for `Post-processing metric data is complete.` in the log, or for
    `Could not open the metric data file` in a `-q` run (see above).
  - vtune-lite is the application's parent, so end the application, not vtune-lite. vtune-lite then exits; ending
    vtune-lite instead leaves the application running. End only the child of this run's vtune-lite, whose pid is in
    the name of its `vtune-lite.<pid>.<host>` result directory (PowerShell):

    ```powershell
    $v = (Get-Item C:\vtl\trace1\vtune-lite.*).Name.Split('.')[1]
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$v AND Name='app.exe'" |
      ForEach-Object { taskkill /F /PID $_.ProcessId }
    ```

    `taskkill /F /IM app.exe` would end every process of that name, including ones that are not part of the run.
