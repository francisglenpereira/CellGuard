## 12. Software engineering fundamentals

Common fresher questions, each tied to CellGuard where there is an honest connection. CellGuard is
written in Python and TypeScript. **It contains no Java**, so do not claim Java experience from it.

### 12.1 Object-oriented programming

| Question | Short answer | Link to CellGuard |
|---|---|---|
| What are the four pillars? | Encapsulation hides state behind methods; abstraction exposes what, not how; inheritance reuses and specialises; polymorphism lets one call behave differently by type. | `_Model` encapsulates the HiGHS object. |
| Composition or inheritance? | Prefer composition: fewer hidden couplings, easier to change. Use inheritance for a true "is a". | The code composes small functions and dataclasses; `ParseError` inherits `ValueError`. |
| What is SOLID? | Single responsibility, open–closed, Liskov substitution, interface segregation, dependency inversion. | Single responsibility: the checker only checks. |
| What is immutability good for? | No surprise changes, safe to share and cache. | Frozen dataclasses make `lru_cache` safe. |
| Do you need classes everywhere? | No. Pure functions are often simpler. | Most backend logic is functions over data. |

### 12.2 Java fundamentals

| Question | Short answer |
|---|---|
| `==` or `equals()`? | `==` compares references for objects; `equals` compares content if overridden. Override `hashCode` with it. |
| Abstract class or interface? | An abstract class can hold state and constructors and is singly inherited; a class can implement many interfaces, which may have default methods. |
| `final`, `finally`, `finalize`? | Constant or non-overridable; block that always runs after try; a deprecated cleanup hook. |
| Is Java pass-by-reference? | No. It is pass-by-value; for objects the value is a reference. |
| String immutability? | Enables pooling, safe sharing and stable hash codes; build strings with `StringBuilder`. |
| Checked or unchecked exceptions? | Checked must be declared or caught; unchecked extend `RuntimeException`. |

### 12.3 Collections, arrays, strings and hash maps

| Question | Short answer | Link |
|---|---|---|
| `ArrayList` or `LinkedList`? | ArrayList: $O(1)$ index, amortised $O(1)$ append. LinkedList: $O(1)$ insert at a known node, poor locality. | Python lists are dynamic arrays. |
| How does a hash map work? | A hash picks a bucket; collisions are chained or probed; resizing keeps average $O(1)$, worst $O(n)$. Java turns long chains into trees. | `position` maps cell to variable index. |
| Why must keys be immutable? | A changed key hashes elsewhere and is lost. | Tuples are used as keys. |
| `HashMap` or `ConcurrentHashMap`? | The first is not thread-safe; the second allows concurrent access with fine-grained locking. | |
| Array search and insert costs? | Index $O(1)$, search $O(n)$, binary search $O(\log n)$ if sorted, insert in middle $O(n)$. | |
| Check two strings are anagrams? | Count characters in a map, $O(n)$; or sort, $O(n\log n)$. | |

### 12.4 Exception handling

| Question | Short answer | Link |
|---|---|---|
| Good exception practice? | Catch what you can handle, keep the message useful, never swallow silently, clean up in `finally`. | `stream` kills the process in `finally`. |
| When is catching everything acceptable? | At a boundary that must not leak details. | The child process returns "The calculation failed" without a traceback, which could contain table data. |
| Error or status value? | Exceptions for failure to do the job; values for expected outcomes. | `check_certificate` returns a list of problems; infeasibility raises. |

### 12.5 Multithreading, processes and deadlocks

| Question | Short answer | Link |
|---|---|---|
| Process or thread? | Processes have separate memory; threads share it, cheaper but need synchronisation. | One process per audit. |
| What is the GIL? | A lock in CPython so only one thread runs Python bytecode at a time; CPU work scales with processes. Free-threaded builds exist in newer versions. | A reason to use processes. |
| Concurrency or parallelism? | Dealing with many tasks by interleaving, against running them at the same instant. | asyncio interleaves; solver processes run in parallel. |
| Race condition? | A result depending on timing of unsynchronised access. | The UI ignores updates from a superseded audit run. |
| Four deadlock conditions? | Mutual exclusion, hold and wait, no preemption, circular wait. Break any one. | A pipe whose reader stops can block a writer; the server kills the child. |
| `synchronized` and `volatile` (Java)? | `synchronized` gives mutual exclusion and visibility; `volatile` gives visibility and ordering, not atomic compound updates. | |
| What is a thread pool? | Reused workers with a queue, to bound and cheapen concurrency. | CellGuard bounds jobs with a counter instead. |

### 12.6 JVM and memory management

| Question | Short answer |
|---|---|
| JDK, JRE, JVM? | Tools to build; runtime to run; the machine that executes bytecode. |
| Stack or heap? | Stack: per-thread frames and locals. Heap: shared objects, garbage collected. |
| How does garbage collection work? | Finds objects unreachable from roots; generational collectors assume most objects die young. |
| Class loading and JIT? | Classes load on demand through loaders; hot code is compiled to machine code at run time. |
| How does CPython free memory? | Reference counting plus a cycle collector. |
| Virtual memory and paging? | Each process sees its own address space; pages move between RAM and disk. Thrashing is constant paging. |

### 12.7 Trees, graphs, sorting, searching and complexity

| Question | Short answer | Link |
|---|---|---|
| BFS or DFS? | BFS uses a queue and finds shortest unweighted paths; DFS uses a stack and suits cycles, components, bridges. Both $O(V+E)$. | Both are used. |
| Binary search tree costs? | $O(h)$; $O(\log n)$ if balanced, $O(n)$ if degenerate. | |
| Heap operations? | Insert and pop $O(\log n)$, peek $O(1)$. | Priority queue in Dijkstra. |
| Dijkstra with negative edges? | It can be wrong; use Bellman–Ford. | Costs are non-negative. |
| Quick, merge, heap sort? | Average $O(n\log n)$. Quick: worst $O(n^2)$, in place. Merge: stable, extra space. Heap: in place, not stable. Python uses Timsort. | |
| What does big-O mean? | An upper bound on growth, ignoring constants. | An audit is about $2n$ LP solves. |
| P and NP-hard? | P: solvable in polynomial time. NP-hard: at least as hard as every problem in NP. | General integer programming is NP-hard; TU avoids it. |

### 12.8 DBMS and SQL

CellGuard **has no database**. Say so, then answer from study.

| Question | Short answer |
|---|---|
| Primary and foreign key? | Unique row identifier; a reference to another table's key. |
| Join types? | Inner keeps matches; left keeps all left rows; full keeps both; cross is every pair. |
| `WHERE` or `HAVING`? | Filter rows before grouping, or groups after. |
| Normal forms? | 1NF atomic values; 2NF no partial dependency on a composite key; 3NF no transitive dependency; BCNF every determinant is a key. |
| What is an index? | Usually a B-tree that speeds lookups and ranges at the cost of writes and space. |
| ACID? | Atomicity, consistency, isolation, durability. |
| Isolation problems? | Dirty, non-repeatable and phantom reads; higher levels prevent more, with less concurrency. |
| Second highest salary? | `SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp);` |
| How would you add a database here? | Store audit metadata and results by user, never raw tables without need; index by owner and date. *(Proposed.)* |

### 12.9 Networks, HTTP and REST

| Question | Short answer | Link |
|---|---|---|
| TCP or UDP? | TCP: connection, ordered, reliable. UDP: no guarantees, low overhead. | HTTP here runs over TCP. |
| What happens when you open a URL? | DNS lookup, TCP connection, TLS handshake for HTTPS, HTTP request, response, rendering. | |
| What is DNS? | Maps names to addresses, resolved through a hierarchy and cached. | |
| HTTP or HTTPS? | HTTPS is HTTP over TLS: encryption, integrity, server identity. | A host or proxy would provide TLS. |
| Safe and idempotent methods? | GET is safe; PUT and DELETE are idempotent; POST is neither. | Audit uses POST to keep data out of URLs. |
| What is REST? | Resources addressed by URLs, standard methods, stateless requests. | Stateless JSON API, though action-style routes rather than pure resources. |
| Common status codes? | 200, 201, 204, 301, 400, 401, 403, 404, 413, 422, 429, 500, 504. | 413, 422, 429, 500, 504 are used. |
| What is CORS? | Browser rules for cross-origin requests. | Not needed: same origin serves page and API. |
| 401 or 403? | Not authenticated, or authenticated but not allowed. | No authentication here. |

### 12.10 Git, CI/CD, Docker and cloud

| Question | Short answer | Link |
|---|---|---|
| Merge or rebase? | Merge keeps history as it happened; rebase replays commits for a linear history. Do not rebase shared commits. | Linear `main`. |
| `reset` or `revert`? | Reset moves a branch; revert adds a commit that undoes. Use revert on shared history. | |
| `fetch` or `pull`? | Fetch downloads; pull downloads and integrates. | |
| Merge conflict? | Both sides changed the same lines: edit, test, commit. | |
| CI or CD? | Build and test each change, then deliver or deploy automatically. | CI only. |
| Image or container? | An image is the template; a container is a running instance. | Two-stage image. |
| Container or virtual machine? | Containers share the host kernel; VMs run their own. | |
| IaaS, PaaS, SaaS? | Rent machines; run your code on a managed platform; use finished software. | Render is PaaS (prepared, not used). |
| Horizontal or vertical scaling? | More instances, or a bigger one. | Stateless server allows horizontal. |

## 13. HR and project defence

Keep answers short, specific and true. Where a question assumes teamwork or a workplace you have not
had, say so and describe what you would do. Never invent an incident.

### 13.1 Tell me about yourself

> "I am a computer science student interested in backend and problem-solving work. My main recent
> project is CellGuard, which checks published tables for hidden values that can be calculated back.
> I enjoy work where I can verify that the answer is right. I am looking for a role where I can
> build software properly and learn from experienced engineers."

Adjust the first sentence to your real degree and year.

### 13.2 Explain your strongest project

Use the [60-second introduction](#1-the-60-second-introduction), then offer: "I can go into the
mathematics, the architecture or the testing."

### 13.3 Why did you choose this project?

> "I wanted a problem where mathematics is necessary, not decoration, and where correctness can be
> checked. Disclosure in tables is a real concern and small enough to build completely."

### 13.4 What was your personal contribution?

Answer from what you actually did. A truthful structure:

> "I chose the problem and set the scope and rules, including that no answer counts unless it is
> verified. I used coding assistance, and I ran it, checked it against the tests and studied how it
> works. I can walk you through any part."

Change or remove any clause that is not true for you, and be ready to open a file and explain it.

### 13.5 What was the most difficult bug?

Choose one from [section 7.1](#71-real-defects-and-fixes) and learn it in full. For example:

> "The proof verifier parsed multipliers with Python's Fraction, which also accepts exponent
> notation, so a crafted file could make it build an enormous number and hang. A review found it. A
> failing test came first, then a strict pattern check and moving verification into a killable
> process. I learnt to validate the shape of input before a library parses it."

Say "we found" or "I found" only as is accurate.

### 13.6 Tell me about a disagreement

> "CellGuard was a solo project, so I have no team disagreement from it. A design tension was
> whether to trust the solver or verify everything; verification cost more code, and I kept it
> because a wrong 'safe' is the worst outcome."

If you have a real example from college, use it instead.

### 13.7 How did you handle a deadline?

> "I break work into pieces that each run and are tested, and do the riskiest first. If time runs
> short, what exists still works, and I cut scope rather than testing."

### 13.8 Your manager gives you a Friday deadline

> "I would confirm what Friday must deliver and why, estimate honestly, and say early if it does not
> fit, with options: a smaller scope, more help or a later date. I would not hide the risk or ship
> something unverified without saying so."

### 13.9 A teammate does not contribute

> "I would talk to them privately first, to find out if they are blocked or unclear, agree small
> concrete tasks and check in. If it continued and threatened the work, I would raise it with the
> lead, describing facts rather than judging them."

### 13.10 Your project fails during a demo

> "Stay calm, say what should happen, and try the sample data once more. If it still fails, I show
> the screenshots in the user manual and the passing tests, explain what I would check, and follow
> up after. CellGuard runs locally, so I avoid depending on the venue network."

Rehearse: start the server before you walk in, and keep the 4×4 sample as your demo.

### 13.11 What did you learn?

> "That a result and a reason to believe it are different things. Separating the solver from the
> checker, and testing against brute force, changed how I think about correctness. I also learnt how
> much hidden trust sits in input handling."

### 13.12 Why should we hire you?

> "I can take a problem from a clear statement to a working, tested system, and I am honest about
> what it does not do. I am a fresher, so I will need guidance on production systems, and I learn by
> verifying rather than assuming."

### 13.13 Strengths and weaknesses

> "Strength: I check my claims, with tests and by being clear about limits. Weakness: I have not yet
> run software for real users at scale, so my instincts about operations are from study. I am
> working on it by learning monitoring and deployment."

Use a weakness that is actually yours.

### 13.14 What would you do differently?

> "I would talk to someone who publishes such tables before building, because rounded totals and
> linked releases may matter more than features I added. I would also add page routes early so work
> survives a refresh."

## 14. Final checklist before an interview

- Say the 60-second introduction aloud twice.
- Derive $(17+14)-(13+15)=3$ on paper without looking.
- Explain why LP gives integers here, in two sentences.
- Write the certificate inequality from memory.
- Draw the architecture from memory.
- Open [[backend/cellguard/solve/bounds.py#_side]] and explain every line.
- Run the application and repair the sample once.
- Know three limitations and one proposed improvement for each.
