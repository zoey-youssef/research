# Rented GPU machines

`tools/pods` runs a list of jobs on rented GPU machines ("pods"), today at Runpod: it rents a pod
per job, copies the inputs in, starts the job, copies the output back while it runs, and deletes the
pod once every file is back and checked. It is built around three bad outcomes: a forgotten pod that
keeps billing, a pod deleted before its results are safe, and a leaked key.

Standing decisions (the user, 2026-12-15): Runpod, Secure Cloud only (the code can't ask for
anything else). Game ROMs may go to a Runpod pod for a run: a private copy of just what the run needs,
deleted with the pod, never in an image, template or shared volume. A spending cap is always set.
**Nothing is rented before the user has approved the plan and its cap.** The tool isn't tied to one
provider (the user, 2026-12-16), but **the OK for ROMs and other private data is for Runpod alone**:
for any other provider the repo's owner must give a new one first.

Files: `cli.py` (the commands), `joblist.py` (the list), `runner.py` (a job's way through its
phases), `money.py` (the cap), `provider.py` (what the tool needs of a provider), `providers/runpod.py`
(everything that is Runpod's own), `remote.py` (ssh and scp), `copies.py` (results and their hashes),
`agent.py` (the pod's side), `strays.py`, `state.py`, `times.py`. Python 3.9, standard library only; on the computer that runs it, OpenSSH 7.6 or newer.

## Using it

```sh
python3 tools/pods run    LIST.json --api-key-file KEY --ssh-key SSHKEY   # to the end; again: carries on
python3 tools/pods run    LIST.json --api-key-file KEY --ssh-key SSHKEY --stop   # wind down
python3 tools/pods status LIST.json [--api-key-file KEY]      # jobs, pods and money, as JSON
python3 tools/pods strays LIST.json --api-key-file READKEY [--json]
```

**`run`** keeps everything in the folder named like the list (`seed1.json` -> `seed1/`):
`state.json`, `run.log`, and per job `jobs/<job>/output/`, `logs/` (stdout and stderr per attempt)
and `manifest.json` (the SHA-256 of every file). Keep that folder on a disk that stays: without
`state.json` a new `run` refuses to start while the list's pods are on the account.

| Exit code of `run` | Meaning |
|---|---|
| 0 | Every job succeeded, its results are here, no pod is left. The last lines say whether they are a strict copy ("How it works") |
| 1 | All jobs are over and no pod is left, but a job failed (its output is here too) |
| 2 | Not started: a bad list, key or state file (one about another provider's pods included), or the provider can't be read, and no pod is left from before. Or another `run` of this list is going: then that one looks after its pods, so leave them alone |
| 3 | Something is unfinished: not started (cap, credit, no machine, refused), stopped, or out of replacements. No pod is left. `run` again goes on from the last copies |
| 4 | **A pod may still be billing.** Run it again, or delete the pod in the provider's console. Also when a restart fails (a missing key, a damaged list) while pods from before are up |

It can be killed at any point and started again with the same command. On TheaterPC it is a
resumable launcher job ([pc-launcher.md](pc-launcher.md)) whose resume command is the same command;
the launcher runs one job at a time, so nothing else can be queued there meanwhile. Killing `run`
(or `launch.py cancel`) leaves the pods running: cancel it, then run `--stop`.

**`--stop`** starts nothing, stops the running jobs, copies their output back and deletes the pods.
A later plain `run` goes on from there; a pod given back this way doesn't count as lost.

**`status`** reads the state that `run` saves, so it works beside it. Look at `problems` first: one
line for each pod that doesn't answer, whose job is over without a strict copy, or that isn't deleted,
with since when, what it costs an hour, and until when at the latest. Empty is good.

**`strays`** exits 0 when every pod on the account is expected, 1 when one isn't, and 2 when it
couldn't look, which is not the same as none. It needs only the list and a read-only key, so it can
run on another computer than `run`. It reports pods that aren't the list's, pods older than their
job allows, stopped pods, and two pods for one job.

## The job list

```json
{
  "name": "gamma-seed1",
  "provider": "runpod",
  "cap_usd": 10,
  "max_pods": 2,
  "replacements": 2,
  "max_resumes": 3,
  "copy_minutes": 30,
  "start_minutes": 30,
  "unreachable_minutes": 120,
  "gpu_wait_minutes": 360,
  "pod": {
    "gpu": "NVIDIA RTX A5000", "max_price_per_hour": 0.30,
    "min_vcpus": 8, "min_ram_gb": 24, "min_cuda": "12.8", "disk_gb": 40,
    "image": "runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404"
  },
  "jobs": [
    {
      "name": "stack-g995-l95-s1",
      "hours": 9,
      "inputs": {"repo.bundle": "in/repo.bundle", "start.sh": "in/start.sh"},
      "command": ["bash", "../in/start.sh"],
      "resume_command": ["bash", "../in/start.sh", "--resume"],
      "output": "out",
      "checkpoint": "ckpt-*.pt"
    }
  ]
}
```

Every field is required except a job's `checkpoint`, and an unknown one is an error.

| Field | Meaning |
|---|---|
| `name` | Lowercase letters, digits and dashes. Pods are called `<list>-<job>-<n>` |
| `provider` | Who rents out the pods: `runpod`, the only one there is ("Providers"). The state remembers it, and a list with the same folder but another provider is refused |
| `cap_usd` | The most the whole list may cost ("Money") |
| `max_pods` | Pods at once |
| `replacements` | Pods a job may lose before it is given up. 2 means at most 3 pods |
| `max_resumes` | How often a job that died without an exit code is resumed on its pod |
| `copy_minutes` | How often the output is copied back while the job runs: the most work that a lost pod costs |
| `start_minutes` | How long a pod may take to answer over ssh, image download included |
| `unreachable_minutes` | How long a pod that the provider calls running may not answer over ssh before it is given up and replaced, which loses the work since the last copy. Time counts only while the trouble is surely not ours ("When something keeps failing"). Use 120 |
| `gpu_wait_minutes` | How long to go on asking, every 5 minutes, when no such machine is free |
| `pod` | What every pod must have. `max_price_per_hour` is without the disk. `gpu` (Runpod's GPU id) and `image` are Runpod's own fields, and its module checks them; the others are the same for every provider |
| `hours` | The time the job may take, setup and copying included. The pod's timer is 1.5 times this |
| `inputs` | Name on the pod -> local file, relative to the list. Files only: pack folders |
| `command`, `resume_command` | The program and its arguments, not a shell line |
| `output` | The folder to bring back, relative to the job's working directory |
| `checkpoint` | Optional, but name it if the job can resume: a pattern for its checkpoint files, relative to `output` (`*` also matches `/`). A copy without any then never replaces one that has some: both are kept until a copy has one again, and a new pod resumes from the one that has. While no copy has had a match, the log says so after each one and `status` as the job's `checkpoint_warning`: check the pattern then |

`cap_usd` and the other numbers may change between runs. A job's commands, output folder and input
names may not once it has had a pod, and a replacement pod must get the same input files.

**What a job can rely on:**

- It starts in an empty working directory. `PODS_IN` is the folder of its inputs, `PODS_OUT` its
  output folder (made before it starts), `PODS_ATTEMPT` 1, 2, ... and `PODS_KIND` `start` or
  `resume`.
- Its environment is that of an ssh command, without any variable named like a key, token, secret
  or password. The image's own variables aren't set, so it sets what it needs.
- Two runs on one GPU are one job. The tool doesn't look inside.
- `resume_command` gets the output folder as some copy had it. On a new pod nothing else is there:
  it must set up the rest again (clone, packages), and an output folder inside the clone would be
  in the clone's way, so keep it outside. A copy taken while the job runs holds each file as it
  was at some moment of the copy, not all at the same moment. Write checkpoints to a temporary
  name and rename them, as for any resume after a crash, and **keep the last two**: a job that writes
  a checkpoint and then deletes the one before can do both while a copy is made. The copy looks again for
  new files at its end, and the log names what vanished, but two checkpoints are what makes it safe.
- A link to a file is copied as that file. Links to folders aren't copied, and the log names them.
- Exit 0 is success. **Exit 75 says "this machine won't do"** (too slow, a broken GPU): the output is
  copied back, the pod deleted, and the job resumed on another one, which counts as a lost pod. Any
  other code is a failure: the output is copied back, the pod deleted, and the job not run again.
- **It must end what it started.** A process in a session of its own that goes on writing to the output
  keeps the pod, and its bill, until its timer ("How it works").
- The pod's disk must hold the output three times over, since a copy is packed there first.
- File names must also be allowed on the computer that runs the tool (on Windows no `:` or `?`,
  nothing that differs only in case). Otherwise the results stay packed as `copy-<n>.tar`, and
  `run` ends with exit 1 and says so.

## How it works

```mermaid
stateDiagram-v2
  [*] --> creating: the request and its key are saved first
  creating --> starting: the provider made the pod
  starting --> setup: ssh answers, and the pod is what was asked for
  setup --> running: inputs checked, job started
  running --> setup: the job died without an exit code
  running --> final: the job ended, is over its time, or everything stops
  final --> deleting: every file is here with its SHA-256
  starting --> deleting: never came up, or not what was asked for
  setup --> final: the job can't be resumed
  running --> deleting: pod lost
  final --> deleting: the provider says the pod is dead
  deleting --> gone: the provider no longer has it
  gone --> creating: lost, and replacements are left
  gone --> [*]
```

- **One pod per job.** The request is saved with a random key before it is sent. If the answer is
  lost, or `run` is killed, the same request goes out again, and the provider answers with the same
  pod instead of making a second one (Runpod's `Idempotency-Key`, for 24 hours). Close to that limit
  the request isn't sent again, as it could make a second pod by then. `run` looks on the account
  instead, by name and stop time, and takes over what it finds. Only once the limit has passed and
  the whole list hasn't got the pod does it ask for another, with a new name and key. The old one
  then counts as spent up to its stop time, since it may have run and been billed under an id that
  never reached us. A pod that comes more than `start_minutes` after the first request is given
  back, since its timer would cut the job short, and another is asked for. A lock keeps two `run`s
  of one list apart. Pods are told apart by id, so a run of the same list from another folder or
  computer is noticed and refused, and its pods are left alone.
- **The pod is checked before any file goes there:** Secure Cloud, no volume, the GPU, vCPUs, RAM,
  price, that it stops when we asked, and that it will be deleted when its timer ends. Anything else
  is deleted.
- **On the pod,** `agent.py` starts the job in a session of its own, so a lost connection doesn't end
  it, and keeps its exit code in a file. Starting an attempt twice starts it once.
- **A copy** is made on the pod, packed as one file with the SHA-256 of every file in it, and checked
  here: the package, then each file, and that none is missing or extra. Only then does it replace
  the copy before it. The last one, after the job's end, is a **strict copy**: it also reads the pod's
  files a second time, and fails if anything changed meanwhile.
- **`final` has one way out to `deleting`,** a strict copy, unless the provider says the pod is dead. If
  copying fails it is tried again every minute, with the pod kept and the log saying THE RESULTS ARE
  NOT SAFE YET, until the pod's own timer ends it. A pod lost there is replaced like any other, from
  the last copy.
- **An ordinary copy as well, after three strict ones failed.** Usually the job left something running
  that goes on writing. Every file's hash is right in an ordinary copy too, but the files are from
  different moments. It is renewed every `copy_minutes` while the strict one is still tried. If the pod
  ends first, the job counts as over, with its own exit code, and isn't run again: the log, `status`
  and the last lines of `run` say that its results are an ORDINARY COPY, and the log names files that
  changed.
- **A deletion counts when the provider no longer has the pod,** not when it says yes.
- **Over its time:** shortly before its pod's timer would end (30 minutes, or a tenth of the timer if
  that is less), the job is stopped and copied back. If it had its `hours` on that pod it is marked
  failed, otherwise it goes on from there on another pod. A job that ended by itself before it was
  stopped counts as ended, with its own exit code.

## When something keeps failing

One failure of any step only costs a minute. For one that never works again, three rules hold:

- **A pod on which nothing has run** is deleted: after `start_minutes` when it can't be reached, or
  after ten failures in a row while it is set up.
- **A pod that may hold results is kept** until a copy passed or its own timer ends it. The one
  exception is a *running* job's pod that doesn't answer for `unreachable_minutes`.
- **`run` stays** for as long as any job can still get somewhere, and goes on trying the others.
  The pod's stop time is the last moment it waits for. A pod that is still up then, with neither its
  timer nor the stop time having worked, is deleted, copied or not: it would bill without end.

Time towards `unreachable_minutes` counts only while the provider says that the pod runs, ssh works here, and
another pod of the list has answered in the last 5 minutes. So **a list's only pod is never given up
for being unreachable**: it is kept until its timer ends it. `run` also refuses another ssh key than
the one its pods were made with while any of them may be up.

| What never works | What `run` does | Left billing |
|---|---|---|
| Reading the account at the start | Asks for an hour (or `gpu_wait_minutes`, if longer), or, with pods up from before, until their stop time. Exit 2 or 4 | Pods from before, until their timers |
| Reading the credit | Starts no pod. Exit 3 | Nothing |
| Reading the billing record | Counts its own estimate | Nothing |
| Asking for a pod, refused | Starts no more pods, or for "no such machine" asks for `gpu_wait_minutes`. Exit 3 | Nothing |
| Asking for a pod, no answer | Asks again with the same key until the stop time it asked for. Exit 4 | Perhaps one empty pod, until its timer |
| The same, and then reading the account, once the key is too old to ask again | Asks for nothing, and looks again until the stop time. Exit 4 | Perhaps one empty pod, until its timer |
| Looking at a pod that starts | Deletes it after `start_minutes`. Exit 4, as the deletion can't be confirmed | Nothing |
| Deleting, refused | Tries for an hour, and then every 5 minutes while another job goes on. Exit 4 | The pod, until its timer |
| Deleting, no answer | Tries until the stop time | The pod, until its timer |
| ssh or scp to a new pod, or any step before the job starts | Deletes it, and takes a replacement. Once the pod has answered, time when ssh can't start here or its key can't be read doesn't count | Nothing; in that last case the empty pod, until near its timer |
| Starting or resuming the job | Copies back, then deletes the pod and takes a replacement | Nothing |
| ssh while the job runs | See above | The pod, for `unreachable_minutes` or until its timer |
| ssh, packing or scp once the job is over | Goes on trying | The pod, until its timer |
| A strict copy, as files keep changing | Takes an ordinary one too, and goes on trying. Exit as the job ended | The pod, until its timer |
| Finding the job's folder on the pod | While it runs: gives the pod up and takes a replacement, from the last copy. Once it is over: copies nothing over the last copy | Nothing; the pod, until its timer |
| Saving `state.json` before a pod has run anything | Deletes the pod. Exit 3 or 4 | Nothing |
| Saving `state.json` later, or a copy | Goes on trying: the disk may get room again. Exit 3 or 4 | The pod, until its timer |
| Deleting an old copy here, writing `run.log` or to the terminal | Goes on | Nothing |
| Reading an input | Starts no pod for that job. Exit 3 | Nothing |
| Unpacking the results | They stay as `copy-<n>.tar`. Exit 1 | Nothing |

## Money

**The cap.** `run` starts a pod only if what was spent, plus the most that the running pods may still
cost, plus the most that the new one may cost, stays within `cap_usd`. The most a pod may cost is its
price and disk from the request until its stop time: `start_minutes` + 1.5 x `hours` + 1 hour. So
a 9-hour job at up to $0.30 an hour expects at most $2.75 but reserves $4.61. What a pod did cost is the larger of
the provider's billing record and our own count, since the record lags. If the cap is spent all the same
(the provider bills more than its price), everything is copied back and deleted.

**The credit.** At $0 Runpod deletes every pod and its data. So the account's balance must also
cover the running pods and the new one, or nothing is started.

What ends a pod at Runpod, from first to last:

1. `run`, once the results are here.
2. The pod's own timer, 1.5 x `hours` after its container starts: the main process exits, and Runpod
   deletes the pod (`restarts`: `NEVER`, `terminateOnExit`). This needs nobody on our side.
3. Runpod's `stopAt`, an hour after the latest end of that timer. It only stops the pod, but a pod
   without a volume costs nothing once stopped. `run` and `strays` still report it.
4. The hourly `strays`, from another computer.
5. The prepaid credit, with auto-pay off.

A short `stopAt` that `run` keeps pushing back (Runpod's docs suggest it) would end a forgotten pod
sooner. We don't use it: a stop wipes the disk, so an hour without internet here would cost the work.

## Providers

Everything that only one provider does is in one module, `tools/pods/providers/<name>.py`: its calls,
its field names and statuses, the request for a machine, the check of what came back, its prices, its
key, and its own fields in the list's `pod`. The rest of the tool works with `provider.py`:

| In `provider.py` | What it is |
|---|---|
| `Provider` | What needs no key: the request for a machine, the check that a machine is the one asked for (`wrong`) and ours (`ours`), what it costs an hour, and `connect` |
| `Account` | The calls, made with a key: `create`, `get`, `list`, `delete`, `balance`, `billed` |
| `Machine` | What a call says of a machine: id, name, price, when it was made, its ssh address, and its state: `starting`, `running`, `stopped` or `gone` |
| `Refused`, `NoAnswer` | The only two ways for a call to fail. The tool treats them very differently: after `NoAnswer` the thing may have happened |

**The guarantees.** The tool's safety rests on five things that only the provider can do. A module
says in `guarantees` how each is met:

| | What the tool relies on | Runpod |
|---|---|---|
| `ends` | A machine is deleted at the end of its timer, and costs nothing after its stop time, with nobody left to ask for it | The container's main process is the timer, and `restarts` deletes the pod when it exits. `stopAt` stops what is still there |
| `once` | A create repeated within a stated time (`repeat_s`) never makes a second machine | `Idempotency-Key`, for 24 hours |
| `money` | A machine's real price, what was billed and the balance can be read | `cost` and the two billing calls |
| `deleted` | Whether a deleted machine is really gone can be read | `GET` of the pod and of the list |
| `private` | Only machines in the company's own data centres, never a stranger's | `cloud` is `SECURE`, asked for and checked |

A provider that can't do one of them itself must bring a replacement in its module, such as a timer on
the machine that deletes it through the API. **One that leaves a guarantee out is refused** as soon as a
list names it, for every command. There is no option to go on without.

**To add one:**

1. Get the owner's OK for the provider, and a separate one for ROMs and other private data.
2. Write `providers/<name>.py` with a `Provider` named `PROVIDER`. A list can then name it: nothing
   else in the tool changes.
3. Write its stand-in and put it through the tests ("Tests" says what it must prove).
4. Write its part of "What only the real service can show", and check that on machines that cost cents.

## Keys

| Key | Who holds it | Rights |
|---|---|---|
| API key for `run` | A file on the computer that runs it | `pods:read`, `pods:write`, `billing:read` |
| API key for `strays` | A file on another computer | `pods:read` |
| ssh key, made for one experiment | The computer that runs `run` | The pods get its public half |

- The user makes the account, the credit and the keys, and puts them in place. A key file holds the
  key alone on one line, and only its user may read it: `chmod 600 KEY`, or on Windows
  `icacls KEY /inheritance:r /grant:r "%USERNAME%:R"`. On a Mac or Linux the tool refuses a file that
  others can read. **On Windows it doesn't check.**
- Keys are named by their files, never given as arguments or variables. The API key leaves the tool
  in one header, over https, to its provider, and redirects aren't followed. Every line that is printed or
  logged is searched for it all the same.
- The public key goes to the pod without its comment, which often names a user and a computer. It
  goes as the pod's `PUBLIC_KEY` variable, so the account needs no ssh keys.
- Runpod puts an API key of its own in every pod. The container's start command drops it before
  anything else runs, and the agent drops it, and all that look like it, from the job's environment.
- A pod's host key is accepted on first use and must stay the same. The user's own ssh settings and
  agent aren't used, so nothing of theirs is forwarded.
- Revoke the API keys and delete the ssh key when the experiment is over.
- `state.json` and `run.log` hold pod ids, addresses and prices. Don't commit them.

## What only the real service can show

The tests use a stand-in for Runpod that follows its published API description (read 2026-12-15).
These are still assumptions. Check them on pods that cost cents, before anything long.

**First of all:** `lib/gthrun/check.sh --cuda` and `lib/gthrl/check.sh --cuda` on a pod. The Linux CUDA
packages, both scripts and the memory guard in a container have never run on a GPU.

1. The image starts sshd from `/start.sh` with `PUBLIC_KEY`, and has `python3`, `bash` and
   `/usr/bin/env`. `entrypoint` and `cmd` together replace the image's own start command. The API
   description contradicts itself here: `PodSsh` says that a pod made without `startSsh` has no ssh at
   all, while `startSsh` is described as only setting `PUBLIC_KEY`, unless the request does. We set it
   ourselves and don't send `startSsh`. If ssh never answers, register the public key with the account
   (`PUT /v2/account/ssh-keys`, which the key for `run` may not be allowed to do) and send `startSsh`.
2. When the timer ends, the pod is **deleted**, not only stopped. Start a list with a tiny `hours`,
   kill `run`, wait, then look with `strays` and in the console.
3. `stopAt` is accepted together with `restarts`, comes back as it was sent, and stops the pod on time,
   also one that is still `PROVISIONING`, whose own timer hasn't started.
4. The same `Idempotency-Key` and body returns the same pod; also after `stopAt` has passed, and
   409 once the pod is deleted. The API description gives 409 a second meaning, the account's limit
   on GPUs or vCPUs at once. To a first request it can only mean that, and nothing was made. To a
   repeated one the tool takes it as "deleted" and counts a lost pod, which may be one too many. Note
   the text of both, so that the tool can tell them apart.
5. A deleted pod leaves the list within minutes, and `GET` then answers 404 or `TERMINATED`.
6. `cost` is the GPU's hourly price without the disk, and is set as soon as the pod is made. So are
   `cloud`, `gpu.vcpuCount`, `gpu.memory`, `restarts` and `stopAt`.
7. Secure Cloud pods get a public address for `22/tcp`, with `ssh.direct` filled in, and keep it.
8. How far the billing record lags, and whether it keeps a deleted pod.
9. No free machine is a 400. The API description says so, but also that a bad request is.
10. The scopes in "Keys" are enough, and a key can be limited to them.
11. `RUNPOD_API_KEY` is in no process's environment on the pod and not in `/etc/rp_environment`.
12. A job started over ssh survives the end of the connection, and Windows' ssh and scp accept the
    options and paths used (`tools/pods/tests` checks the options against the ssh it finds).
13. How fast copies go, and how much shared memory, CPU and RAM the container really has: the pod's
    `machine` in `status`.

## Tests

```sh
python3 -m unittest discover -s tools/pods/tests -t tools    # about 11 minutes
```

CI runs them on Linux and Windows (`.github/workflows/pods.yml`). Their pods have timers of seconds: on a
slow or busy computer set `PODS_TEST_SLOW=3`, which makes those three times as long. `cloud.py` stands in
for a provider, with folders as its pods; `fake_ssh.py` stands in for ssh and scp; the agent and the
jobs are real processes. `test_kill.py` kills `run` before and after every request, ssh command
and write, starts it again, and checks that one pod was made, the job ran once, its results
were here before the delete, and no pod is left. `test_failures.py` lets each call fail once, and then
for good: it is the table above.

**They run against the interface, not against Runpod.** The tests name calls as `Account` does
(`create`, `get`, ...) and faults by what they mean ("busy", "refused", "no machine"). How that looks in
Runpod's API is in `stand_ins/runpod.py`, and `PODS_TEST_PROVIDER` says which provider to run against
(`runpod` if it isn't set). Only `test_runpod.py` knows Runpod's own requests, statuses and key.

A new provider needs `stand_ins/<name>.py`, a `StandIn` made from `cloud.Cloud`, written from the
provider's published API description and not from our module, and checking what it is sent. Then it is
added to `provider` in `.github/workflows/pods.yml`. It must pass, with no test changed or skipped:

- `test_provider.py`: each guarantee, call by call. The timer and the stop time end a machine that nobody
  asks for; the same request gives the same machine; price, billing and balance can be read; a delete
  that did nothing shows; every way in which a machine can be another than the one asked for is noticed;
  each fault comes out as `Refused` or `NoAnswer`, without the key in it.
- `test_kill.py`, `test_failures.py` and `test_run.py`: what `run` does with it when things go wrong.
- A file of its own like `test_runpod.py`, with the exact bytes of its create request.

A stand-in shows that the module does what the description says, not that the description is true.
That is what the trial is for.

Left out until something needs it: a second provider, volumes, several GPUs per pod, choosing a GPU by
price, several lists at a time.
