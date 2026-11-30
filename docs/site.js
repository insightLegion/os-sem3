// Course site: hash routes (#/, #/unit-N, #/syllabus, #/assignments, #/how-to-use, #/references)
// and a PDF.js viewer that draws pages only when they scroll into view.
import * as pdfjs from "./vendor/pdfjs/pdf.min.mjs";

pdfjs.GlobalWorkerOptions.workerSrc = "./vendor/pdfjs/pdf.worker.min.mjs";

const UNITS = [
  {
    n: 1, title: "Introduction and OS structure", lectures: 3, slides: 50, questions: 20,
    intro: "What an operating system is, why every computer needs one, and how it is built. We follow the OS from the first batch systems to the phone in your pocket, then look inside: the services it gives, the system calls that ask for them, and the ways to arrange the kernel.",
    topics: [
      "Generations of operating systems, from batch jobs to time-sharing and mobile",
      "Types of OS: batch, multiprogramming, time-sharing, multiprocessor, real-time, distributed, embedded",
      "OS services and **system calls**: user mode, kernel mode and the trap between them",
      "Structure of an OS: **monolithic**, **layered**, **microkernel**, modular and hybrid kernels",
      "The **virtual machine**: hypervisors, containers and why they matter",
      "Case study: UNIX and Windows, side by side",
    ],
    lab: "From the lab: the shell, a few commands, and how `ls` reaches the kernel (`strace`).",
  },
  {
    n: 2, title: "Processes, threads and CPU scheduling", lectures: 10, slides: 50, questions: 19,
    intro: "A program on disk does nothing. A process is that program running. This unit follows a process through its life, shows how the OS switches between many of them, and how threads let one process do several things at once. Then we decide who gets the CPU next, with worked Gantt charts for every algorithm.",
    topics: [
      "Process: definition, states and transitions, the **Process Control Block (PCB)**, context switching",
      "Process relationship: parent, child, `fork()`, `exec()`, `wait()`, zombies and orphans",
      "Threads: states, benefits, user-level vs kernel-level threads, multithreading models",
      "Scheduling objectives, long, medium and short-term schedulers, the dispatcher",
      "Criteria: CPU utilisation, throughput, turnaround, waiting and response time",
      "Algorithms: **FCFS**, **SJF**, **SRTF**, **Round Robin**, priority with aging, multilevel queues",
      "Multiprocessor scheduling and real-time scheduling: **Rate Monotonic** and **EDF**",
    ],
    lab: "From the lab: `fork()`, `getpid()` and `getppid()`, and fork puzzles.",
  },
  {
    n: 3, title: "Inter-process communication", lectures: 5, slides: 50, questions: 19,
    intro: "When two processes share data, timing decides the result. This unit shows how a race condition breaks a simple counter, and builds the tools that stop it: from Peterson's solution and atomic instructions to semaphores, monitors and messages. We finish with the classical problems every OS course solves.",
    topics: [
      "Race conditions, the **critical section** and its three requirements",
      "Software solutions: strict alternation, **Peterson's solution**, Dekker and the Bakery algorithm",
      "Hardware solutions: disabling interrupts, TestAndSet, Swap, compare-and-swap",
      "**Semaphores** (counting and binary), event counters and sequencers, **monitors**",
      "Message passing: direct and indirect, blocking and non-blocking, buffering",
      "Classical problems: producer-consumer, readers-writers, dining philosophers, sleeping barber",
    ],
    lab: "From the lab: `pipe()` with `fork()`, and producer-consumer with POSIX semaphores.",
  },
  {
    n: 4, title: "Deadlocks", lectures: 5, slides: 48, questions: 20,
    intro: "Four cars at a crossing, each waiting for the next: nobody moves, ever. This unit names the four conditions that cause a deadlock, then shows the three ways an OS can respond: make one condition impossible, look ahead and refuse unsafe requests (the Banker's algorithm), or let it happen and recover.",
    topics: [
      "Definition, system model and the four **necessary conditions**",
      "Resource-allocation graphs: when a cycle means deadlock, and when it does not",
      "Deadlock **prevention**: break one condition",
      "Deadlock **avoidance**: safe states and the **Banker's algorithm**, with full worked examples",
      "Deadlock **detection** (wait-for graph, detection algorithm) and **recovery**",
      "IPC problems as deadlock examples; deadlock vs livelock vs starvation",
    ],
    lab: "From the lab: the Banker's safety check in C, and a resource-allocation-graph detector.",
  },
  {
    n: 5, title: "Memory management", lectures: 5, slides: 47, questions: 20,
    intro: "Every program thinks it has the whole memory to itself. This unit shows how the OS keeps that promise: from simple partitions to paging, the hardware that translates every address, and virtual memory, which lets programs bigger than RAM run by keeping only the needed pages in memory.",
    topics: [
      "Logical and physical addresses, address binding, the MMU and base/limit registers",
      "Contiguous allocation: fixed and variable partitions, first, best and worst fit",
      "Internal and external **fragmentation**, compaction",
      "**Paging**: page tables, TLB and effective access time, protection and sharing",
      "**Virtual memory**: demand paging, page faults, locality, working set, the dirty bit",
      "Page replacement: **Optimal**, **FIFO**, **Second Chance**, **NRU**, **LRU**, Belady's anomaly",
    ],
    lab: "From the lab: placement algorithms and page replacement, traced step by step.",
  },
  {
    n: 6, title: "I/O, file and disk management", lectures: 5, slides: 50, questions: 20,
    intro: "How the OS talks to keyboards, disks and networks, and how it turns a spinning disk into files and folders. We follow one `read()` from your program down to the controller, schedule the disk arm, and see how a file system finds, stores and protects your data.",
    topics: [
      "I/O hardware: devices, controllers, polling, interrupts and **DMA**",
      "I/O software: interrupt handlers, device drivers, device-independent software, buffering",
      "Disk structure and access time; disk scheduling: **FCFS**, **SSTF**, **SCAN**, **C-SCAN**, LOOK",
      "Files: attributes, operations, types, access methods, directory structures",
      "Allocation: contiguous, linked (FAT), indexed (inode); free-space management",
      "Disk management: reliability and RAID, formatting, boot block, bad blocks",
    ],
    lab: "From the lab: `ls -l` permissions, `chmod`, and a disk-scheduling simulator.",
  },
];

const $ = (s, el = document) => el.querySelector(s);
const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// tiny inline markup: **bold**, `code`
const md = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
const files = (n) => ({ pdf: `slides/unit${n}.pdf`, pptx: `slides/unit${n}.pptx`, asg: `assignments/unit${n}.pdf` });

function nav() {
  $("#unit-nav").innerHTML = UNITS.map(
    (u) => `<a href="#/unit-${u.n}"><span class="n">Unit ${u.n}</span><span class="t">${esc(u.title)}</span></a>`
  ).join("");
}

const pages = {
  home() {
    return `
      <h1>Operating Systems</h1>
      <p>Lecture slides and assignments for <strong>Operating Systems (PCC-IT503)</strong>, B.Tech Information Technology,
      Semester 3. Six units, from what an operating system is to how it stores your files.</p>
      <p>Each unit has a <strong>slide deck</strong> (read it here, or download the PowerPoint to present or edit) and an
      <strong>assignment</strong> with questions from easy to hard and a worked solution under every question.</p>
      <span class="tag">Units</span>
      <table>
        <thead><tr><th>Unit</th><th>Topic</th><th>Lectures</th><th>Material</th></tr></thead>
        <tbody>${UNITS.map((u) => {
          const f = files(u.n);
          return `<tr><td>${u.n}</td><td><a href="#/unit-${u.n}">${esc(u.title)}</a></td><td>${u.lectures}</td>
            <td><a class="btn yellow" href="#/unit-${u.n}">Slides</a><a class="btn grey" href="${f.asg}" target="_blank" rel="noopener">Assignment</a></td></tr>`;
        }).join("")}</tbody>
      </table>
      <p class="note">New here? Read <a href="#/how-to-use">how to use these notes</a>.</p>`;
  },

  unit(n) {
    const u = UNITS.find((x) => x.n === n);
    if (!u) return pages.notfound();
    const f = files(n);
    return {
      html: `
      <div class="actions">
        <span class="meta">${u.lectures} lectures · ${u.slides} slides · ${u.questions} questions</span>
        <a class="btn yellow" href="${f.pdf}" target="_blank" rel="noopener">Slides (PDF)</a>
        <a class="btn blue" href="${f.pptx}" download>Download PPTX</a>
        <a class="btn grey" href="${f.asg}" target="_blank" rel="noopener">Assignment (PDF)</a>
      </div>
      <h1>Unit ${u.n}: ${esc(u.title)}</h1>
      <p>${esc(u.intro)}</p>
      <span class="tag">We'll cover:</span>
      <ul>${u.topics.map((t) => `<li>${md(t)}</li>`).join("")}</ul>
      <p>${md(u.lab)}</p>
      <p class="note">Each deck ends with a few <strong>Test yourself</strong> questions (answers in the speaker notes of the PPTX).
      The longer questions, with full worked solutions, are in the assignment.</p>
      <div class="viewer" id="viewer"></div>`,
      after: () => viewer($("#viewer"), [
        { label: "Slides", url: f.pdf, download: f.pptx, dlabel: "PPTX" },
        { label: "Assignment", url: f.asg, download: f.asg, dlabel: "PDF" },
      ]),
    };
  },

  assignments() {
    return `
      <h1>Assignments</h1>
      <p>One assignment per unit. Questions go from <mark>Easy</mark> to Medium to Hard: short concept questions first
      (Part A), then numericals and traces (Part B), then long or design questions (Part C). A worked solution follows every
      question, with every step shown.</p>
      <p>Try each question before you read its solution. The numbers in the solutions were computed and checked by a program,
      not typed by hand.</p>
      <table>
        <thead><tr><th>Unit</th><th>Topic</th><th>Questions</th><th></th></tr></thead>
        <tbody>${UNITS.map((u) => `<tr><td>${u.n}</td><td>${esc(u.title)}</td><td>${u.questions}</td>
          <td><a class="btn grey" href="${files(u.n).asg}" target="_blank" rel="noopener">Open PDF</a></td></tr>`).join("")}</tbody>
      </table>`;
  },

  syllabus() {
    return `
      <h1>Syllabus</h1>
      <p><strong>Operating Systems (PCC-IT503)</strong>, B.Tech Information Technology, Semester 3. Three lectures per week.
      Prerequisite: Computer Organization and Architecture.</p>
      <h2>Objectives</h2>
      <ol>
        <li>Learn how the OS handles processes and threads and their communication.</li>
        <li>Learn how memory is managed in contemporary operating systems.</li>
        <li>Gain knowledge of distributed OS concepts: architecture, mutual exclusion, deadlock detection, agreement protocols.</li>
        <li>Know the components and management of concurrency.</li>
      </ol>
      <h2>Units</h2>
      ${UNITS.map((u) => `<h3>Unit ${u.n}: ${esc(u.title)} <span class="note">(${u.lectures} lectures)</span></h3>
        <ul>${u.topics.map((t) => `<li>${md(t)}</li>`).join("")}</ul>`).join("")}
      <h2>Course outcomes</h2>
      <table><tbody>
        <tr><td>CO1</td><td>Explain the structure of different operating systems and their functions.</td></tr>
        <tr><td>CO2</td><td>Identify processes, threads, and the communication between programs and hardware through system calls.</td></tr>
        <tr><td>CO3</td><td>Analyse CPU scheduling algorithms. Inspect process synchronization and its consequences.</td></tr>
        <tr><td>CO4</td><td>Inspect process synchronization and deadlock.</td></tr>
        <tr><td>CO5</td><td>Apply different memory management schemes.</td></tr>
        <tr><td>CO6</td><td>Analyse file systems, I/O devices, disk scheduling and security vulnerabilities.</td></tr>
      </tbody></table>`;
  },

  "how-to-use"() {
    return `
      <h1>How to use these notes</h1>
      <span class="tag">Before class</span>
      <ul>
        <li>Skim the unit page: the short introduction and the topic list tell you what the lecture is about.</li>
        <li>Flip through the slides once. Words in <strong>bold</strong> or in the accent colour are the technical terms to learn.</li>
      </ul>
      <span class="tag">After class</span>
      <ul>
        <li>Answer the <strong>Test yourself</strong> questions at the end of each section without looking back.</li>
        <li>Do the assignment in order. Easy questions check definitions; Hard ones are exam-style numericals and design questions.</li>
        <li>Compare your working with the solution step by step, not only the final number.</li>
      </ul>
      <span class="tag">Presenting or editing</span>
      <ul>
        <li><strong>Download PPTX</strong> gives the editable deck. It opens in PowerPoint, Google Slides, Keynote and LibreOffice Impress.</li>
        <li>Slides fade in by themselves when you present; the PDF shows the final state of each slide.</li>
        <li>Speaker notes in the PPTX hold extra explanation and the answers to the Test yourself questions.</li>
      </ul>`;
  },

  references() {
    return `
      <h1>References and credits</h1>
      <h2>Textbooks</h2>
      <ol>
        <li>Silberschatz, Galvin, Gagne: <em>Operating System Concepts Essentials</em>, 9th ed., Wiley.</li>
        <li>William Stallings: <em>Operating Systems: Internals and Design Principles</em>, 5th ed., PHI.</li>
        <li>Charles Crowley: <em>Operating System: A Design-oriented Approach</em>, Irwin.</li>
        <li>Gary J. Nutt: <em>Operating Systems: A Modern Perspective</em>, 2nd ed., Addison-Wesley.</li>
        <li>Maurice Bach: <em>The Design of the UNIX Operating System</em>, PHI.</li>
        <li>Bovet, Cesati: <em>Understanding the Linux Kernel</em>, 3rd ed., O'Reilly.</li>
        <li>Tanenbaum, Bos: <em>Modern Operating Systems</em>, 4th ed., Pearson.</li>
      </ol>
      <h2>Credits</h2>
      <p>Course instructor: Prof. Sayani Manna. Slides, assignments and this site: Trideep Sasmal (InsightLegion).</p>
      <p>The slide design takes its cue from MIT 6.033 lecture slides (MIT OpenCourseWare). Photos and some diagrams come from
      Wikimedia Commons under public-domain or Creative Commons licences; each one is credited on its slide and on the last
      slide of each deck.</p>
      <p>This site uses <a href="https://mozilla.github.io/pdf.js/" rel="noopener">PDF.js</a> (Apache 2.0) and the fonts
      Libre Caslon Condensed, Archivo, Roboto Condensed and Fira Code (SIL Open Font License), all served from this site.</p>`;
  },

  notfound() {
    return `<h1>Page not found</h1><p><a href="#/">Back to the course home</a>.</p>`;
  },
};

let current = null; // the open PDF, destroyed on navigation

function route() {
  const h = location.hash.replace(/^#\/?/, "") || "home";
  const m = h.match(/^unit-(\d)$/);
  let out = m ? pages.unit(+m[1]) : (pages[h] || pages.notfound)();
  if (typeof out === "string") out = { html: out };
  if (current) { current.destroy(); current = null; }
  const main = $("#main");
  main.innerHTML = out.html;
  document.querySelectorAll(".units a, .extra a").forEach((a) => {
    a.toggleAttribute("aria-current", a.getAttribute("href") === `#/${h}`);
    if (a.hasAttribute("aria-current")) a.setAttribute("aria-current", "page");
  });
  const t = main.querySelector("h1");
  document.title = `${t ? t.textContent : "Operating Systems"} · PCC-IT503`;
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
  out.after?.();
}

function viewer(root, docs) {
  root.innerHTML = `
    <div class="bar">
      <div class="tabs" role="group" aria-label="Document">${docs.map((d, i) =>
        `<button type="button" data-i="${i}" aria-pressed="${i === 0}">${d.label}</button>`).join("")}</div>
      <button type="button" data-act="prev" aria-label="Previous page">‹</button>
      <span class="count" aria-live="polite">–</span>
      <button type="button" data-act="next" aria-label="Next page">›</button>
      <button type="button" data-act="out" aria-label="Zoom out">−</button>
      <button type="button" data-act="in" aria-label="Zoom in">+</button>
      <button type="button" data-act="full">Full screen</button>
      <a class="small" data-act="dl" href="#" download>Download</a>
    </div>
    <div class="pages"><p class="status">Loading…</p></div>`;
  const box = $(".pages", root), count = $(".count", root), dl = $('[data-act="dl"]', root);
  let doc = null, zoom = 1, slots = [], seen = null, token = 0;

  async function open(i) {
    const my = ++token;
    root.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.i == i));
    dl.href = docs[i].download;
    dl.textContent = `Download ${docs[i].dlabel}`;
    if (current) { current.destroy(); current = null; }
    box.innerHTML = '<p class="status">Loading…</p>';
    try {
      const task = pdfjs.getDocument({ url: docs[i].url, isEvalSupported: false });
      current = task;
      doc = await task.promise;
    } catch (e) {
      if (my === token) box.innerHTML = `<p class="status">Could not load the PDF. <a href="${docs[i].url}">Open it directly</a>.</p>`;
      return;
    }
    if (my !== token) return;
    layout();
  }

  async function layout() {
    const first = await doc.getPage(1);
    const vp = first.getViewport({ scale: 1 });
    const width = Math.min(box.clientWidth - 32, 1400) * zoom;
    const height = (width * vp.height) / vp.width;
    seen?.disconnect();
    box.innerHTML = "";
    slots = [];
    for (let p = 1; p <= doc.numPages; p++) {
      const d = document.createElement("div");
      d.className = "page";
      d.style.width = `${width}px`;
      d.style.height = `${height}px`;
      d.dataset.p = p;
      box.append(d);
      slots.push(d);
    }
    seen = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && draw(e.target)), { root: box, rootMargin: "400px 0px" });
    slots.forEach((s) => seen.observe(s));
    update();
  }

  async function draw(slot) {
    if (slot.dataset.done) return;
    slot.dataset.done = "1";
    const page = await doc.getPage(+slot.dataset.p);
    const base = page.getViewport({ scale: 1 });
    const scale = (slot.clientWidth / base.width) * (window.devicePixelRatio || 1);
    const vp = page.getViewport({ scale });
    const c = document.createElement("canvas");
    c.width = vp.width;
    c.height = vp.height;
    c.setAttribute("role", "img");
    c.setAttribute("aria-label", `Page ${slot.dataset.p}`);
    await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
    slot.replaceChildren(c);
  }

  function pageNow() {
    if (!slots.length) return 1;
    const h = slots[0].offsetHeight + 16;
    return Math.min(slots.length, Math.max(1, Math.round(box.scrollTop / h) + 1));
  }
  function update() { if (doc) count.textContent = `${pageNow()} / ${doc.numPages}`; }
  function go(p) { slots[p - 1]?.scrollIntoView({ block: "start" }); }

  box.addEventListener("scroll", update, { passive: true });
  root.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.i !== undefined) return open(+b.dataset.i);
    const a = b.dataset.act;
    if (a === "prev") go(pageNow() - 1);
    if (a === "next") go(pageNow() + 1);
    if (a === "in" || a === "out") {
      const p = pageNow();
      zoom = Math.min(2.5, Math.max(0.5, zoom * (a === "in" ? 1.25 : 0.8)));
      layout().then(() => go(p));
    }
    if (a === "full") document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.();
  });
  root.tabIndex = 0;
  root.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === "PageDown") { go(pageNow() + 1); e.preventDefault(); }
    if (e.key === "ArrowLeft" || e.key === "PageUp") { go(pageNow() - 1); e.preventDefault(); }
  });
  let rt;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => doc && root.isConnected && layout(), 250); });
  document.addEventListener("fullscreenchange", () => doc && root.isConnected && setTimeout(layout, 100));
  open(0);
}

nav();
window.addEventListener("hashchange", route);
route();
