// Course site: hash routes (#/, #/unit-N, #/syllabus, #/assignments, #/how-to-use, #/references),
// a PDF.js viewer that draws pages lazily, a bottom-sheet menu on phones, and reading progress.
import * as pdfjs from "./vendor/pdfjs/pdf.min.mjs";

pdfjs.GlobalWorkerOptions.workerSrc = "./vendor/pdfjs/pdf.worker.min.mjs";

const I = {
  book: '<path d="M4 19.5V5a2 2 0 0 1 2-2h14v16H6.5A2.5 2.5 0 0 0 4 21.5zM8 7h8M8 11h6"/>',
  download: '<path d="M12 3v12m0 0-4.5-4.5M12 15l4.5-4.5M4 17v3h16v-3"/>',
  clip: '<path d="M9 3h6v3H9zM7 5H5v16h14V5h-2M8 12h8M8 16h5"/>',
  prev: '<path d="m15 18-6-6 6-6"/>',
  next: '<path d="m9 18 6-6-6-6"/>',
  zin: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8 11h6M11 8v6"/>',
  zout: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8 11h6"/>',
  full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  skip: '<path d="m5 5 7 7-7 7M13 5l7 7-7 7"/>',
  arrow: '<path d="M5 12h14m-5-5 5 5-5 5"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" aria-hidden="true">${I[k]}</svg>`;

// Memes: captions written for this course over CC BY-SA photos from Wikimedia Commons (credited below each).
const UNITS = [
  {
    n: 1, title: "Introduction and OS structure", lectures: 3, slides: 50, questions: 20, summary: 49, partC: 7,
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
    meme: { img: "img/meme-u1.jpg", w: 900, h: 685, top: "Ctrl+Z in 1965:", bottom: "Drop the deck. Start again.",
      alt: "A deck of punched cards held by a rubber band.", credit: "Punched card program deck: ArnoldReinhold, CC BY-SA 3.0" },
  },
  {
    n: 2, title: "Processes, threads and CPU scheduling", lectures: 10, slides: 50, questions: 19, summary: 49, partC: 12,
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
    meme: { img: "img/meme-u2.jpg", w: 900, h: 599, top: "FCFS at the ticket counter", bottom: "One guy booking 40 tickets = convoy effect",
      alt: "A long queue at a railway station ticket window in India.", credit: "Ticket Queue, Bharatpur Junction: David Brossard, CC BY-SA 2.0" },
  },
  {
    n: 3, title: "Inter-process communication", lectures: 5, slides: 50, questions: 19, summary: 49, partC: 8,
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
    meme: { img: "img/meme-u3.jpg", w: 900, h: 933, top: "5 philosophers, 5 forks", bottom: "0 dinners served",
      alt: "Illustration of five philosophers around a round table with a fork between each pair.", credit: "Dining philosophers illustration: Benjamin D. Esham, CC BY-SA 3.0" },
  },
  {
    n: 4, title: "Deadlocks", lectures: 5, slides: 48, questions: 20, summary: 47, partC: 11,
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
    meme: { img: "img/meme-u4.jpg", w: 768, h: 960, top: "Everyone holds one lane", bottom: "Everyone wants the next one",
      alt: "A gridlocked street in New York City with cars blocking the crossing.", credit: "New York City Gridlock: Rgoogin, CC BY-SA 3.0" },
  },
  {
    n: 5, title: "Memory management", lectures: 5, slides: 47, questions: 20, summary: 46, partC: 9,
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
    meme: { img: "img/meme-u5.jpg", w: 900, h: 1194, top: "LRU, explained:", bottom: "Leftovers untouched since Monday go first",
      alt: "An open refrigerator full of food at night.", credit: "Open refrigerator with food at night: W.carter, CC BY-SA 4.0" },
  },
  {
    n: 6, title: "I/O, file and disk management", lectures: 5, slides: 50, questions: 20, summary: 49, partC: 11,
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
    meme: { img: "img/meme-u6.jpg", w: 900, h: 689, top: "SSTF: nearest request first", bottom: "Cylinder 199, waiting since 2019",
      alt: "An opened laptop hard disk drive showing the platter and the read/write arm.", credit: "Laptop hard drive exposed: Evan-Amos, CC BY-SA 3.0" },
  },
];

const $ = (s, el = document) => el.querySelector(s);
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// tiny inline markup: **bold**, `code`
const md = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
const files = (n) => ({ pdf: `slides/unit${n}.pdf`, pptx: `slides/unit${n}.pptx`, asg: `assignments/unit${n}.pdf` });

// The "made by" meme: cutout photo + hand-drawn stack (SVG, wobbled by a turbulence filter).
// Shown directly only on the home page; elsewhere it opens when the name in the footer is hovered or tapped.
const SITE = "https://trideep.vercel.app/";
// Claude-style spark: twelve rounded rays of uneven length around one centre (drawn, not the real logo file)
function spark(cx, cy, r) {
  const wob = [0.05, -0.07, 0.03, 0.08, -0.04, 0.06, -0.08, 0.02, 0.07, -0.05, 0.04, -0.03];
  return wob.map((w, i) => {
    const a = (i * Math.PI) / 6 + w, l = r * (i % 2 ? 0.68 : 0.96) * (1 + w);
    return `M${cx} ${cy}L${(cx + l * Math.cos(a)).toFixed(1)} ${(cy + l * Math.sin(a)).toFixed(1)}`;
  }).join("");
}
function selfMeme(id) {
  const frames = ["main()", "attend_lecture()", "explain_paging()", "draw_this_stack()", "chai_break()"];
  const bw = 210, bh = 46, bx = 470, base = 452;
  const boxes = frames.map((f, i) => {
    const y = base - (i + 1) * bh;
    return `<rect x="${bx}" y="${y}" width="${bw}" height="${bh - 6}" rx="4" class="hd-box${i === frames.length - 1 ? " top" : ""}"/>
      <text x="${bx + bw / 2}" y="${y + bh / 2 + 4}" class="hd-t" text-anchor="middle">${f}</text>`;
  }).join("");
  const topY = base - frames.length * bh;
  return `
  <figure class="self-meme">
    <svg viewBox="0 0 720 600" role="img" aria-labelledby="${id}-t">
      <title id="${id}-t">Trideep Sasmal at a lectern with one hand raised flat, next to a hand-drawn call stack of five frames.
        Text: the stack grows up to here (it actually grows down). An orange spark says Lecturing… (esc to interrupt).</title>
      <defs><filter id="${id}-rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7"/>
        <feDisplacementMap in="SourceGraphic" scale="3.2"/></filter></defs>
      <image href="img/trideep-cutout.webp" x="0" y="72" width="430" height="352"/>
      <g filter="url(#${id}-rough)" class="hd">
        <path d="M300 74 C 380 70, 520 76, 700 72" class="hd-dash"/>
        <path d="M692 64 l 10 8 l -10 8" class="hd-line"/>
        ${boxes}
        <path d="M455 ${topY + 6} L 455 ${base - 8}" class="hd-line"/>
        <path d="M447 ${base - 20} l 8 12 l 8 -12" class="hd-line"/>
        <path d="M${bx - 6} ${base + 4} q ${bw / 2 + 6} 10 ${bw + 12} 0" class="hd-line"/>
      </g>
      <text x="312" y="54" class="hd-h">the stack grows up to here</text>
      <text x="436" y="${base + 38}" class="hd-s">(it actually grows down ↓)</text>
      <a href="#/core-dump" class="dump" aria-label="Lecturing… (a hidden page)">
        <path d="${spark(52, 548, 30)}" class="hd-spark"/>
        <text x="94" y="556" class="hd-spin">Lecturing… <tspan class="sp-meta">(esc to interrupt)</tspan></text></a>
    </svg>
    <figcaption><a class="hand-link" href="${SITE}" target="_blank" rel="noopener">trideep.vercel.app ↗</a>
      <span class="who-line">Trideep Sasmal (InsightLegion) made these slides</span></figcaption>
  </figure>`;
}

function meme(m) {
  return `<figure class="meme">
    <div class="meme-img"><img src="${m.img}" width="${m.w}" height="${m.h}" loading="lazy" alt="${esc(m.alt)} Caption: ${esc(m.top)} ${esc(m.bottom)}">
      <span class="cap cap-top">${esc(m.top)}</span><span class="cap cap-bottom">${esc(m.bottom)}</span></div>
    <figcaption>Photo: ${esc(m.credit)}, Wikimedia Commons. Caption added.</figcaption>
  </figure>`;
}

const pages = {
  home() {
    return `
      <h1>Operating Systems</h1>
      <p class="lede">Lecture slides and assignments for <strong>Operating Systems (PCC-IT503)</strong>, B.Tech Information Technology,
      Semester 3. Six units, from what an operating system is to how it stores your files.</p>
      <p>Each unit has a <strong>slide deck</strong> (read it here, or download the PowerPoint to present or edit) and an
      <strong>assignment</strong> with questions from easy to hard and a worked solution under every question.</p>
      <span class="tag">Units</span>
      <div class="unit-cards">${UNITS.map((u) => `
        <a class="card" href="#/unit-${u.n}">
          <span class="n">Unit ${u.n} · ${u.lectures} lectures</span>
          <span class="t">${esc(u.title)}</span>
          <span class="m">${u.slides} slides · ${u.questions} questions</span>
        </a>`).join("")}</div>
      <p class="note">New here? Read <a href="#/how-to-use">how to use these notes</a>.</p>
      <h2>Who made this</h2>
      ${selfMeme("home")}`;
  },

  unit(n) {
    const u = UNITS.find((x) => x.n === n);
    if (!u) return pages.notfound();
    const f = files(n);
    return {
      html: `
      <h1>Unit ${u.n}: ${esc(u.title)}</h1>
      <div class="meta"><span><b>${u.lectures}</b> lectures</span><span><b>${u.slides}</b> slides</span><span><b>${u.questions}</b> questions</span></div>
      <div class="actions">
        <a class="btn yellow" href="${f.pdf}" target="_blank" rel="noopener">${icon("book")}<span>Slides.pdf</span></a>
        <a class="btn blue" href="${f.pptx}" download>${icon("download")}<span>Slides.pptx</span></a>
        <a class="btn grey" href="${f.asg}" target="_blank" rel="noopener">${icon("clip")}<span>Assignment.pdf</span></a>
      </div>
      <div class="viewer" id="viewer"></div>
      <h2>About this unit</h2>
      <p>${md(u.intro)}</p>
      <span class="tag">We'll cover:</span>
      <ul>${u.topics.map((t) => `<li>${md(t)}</li>`).join("")}</ul>
      <p>${md(u.lab)}</p>
      <p class="note">Each deck has a few <strong>Test yourself</strong> questions (answers in the speaker notes of the PPTX).
      The longer questions, with full worked solutions, are in the assignment.</p>
      <h2>Meme break</h2>
      ${meme(u.meme)}
      ${n < 6 ? `<p><a class="btn yellow" href="#/unit-${n + 1}">Next: Unit ${n + 1} ${icon("arrow")}</a></p>` : ""}`,
      after: () => viewer($("#viewer"), [
        { label: "Slides", url: f.pdf, download: f.pdf, dl: "Download slides (PDF)", jump: u.summary, jumpLabel: "Skip to summary" },
        { label: "Assignment", url: f.asg, download: f.asg, dl: "Download assignment (PDF)", jump: u.partC, jumpLabel: "Skip to Part C" },
      ]),
    };
  },

  assignments() {
    return `
      <h1>Assignments</h1>
      <p class="lede">One assignment per unit, with a worked solution under every question.</p>
      <p>Questions go from <span class="tag">Easy</span> to Medium to Hard: short concept questions first (Part A), then numericals
      and traces (Part B), then long or design questions (Part C). Try each question before you read its solution. The numbers in
      the solutions were computed and checked by a program, not typed by hand.</p>
      <div class="table-wrap"><table>
        <thead><tr><th>Unit</th><th>Topic</th><th>Questions</th><th></th></tr></thead>
        <tbody>${UNITS.map((u) => `<tr><td>${u.n}</td><td>${esc(u.title)}</td><td>${u.questions}</td>
          <td><a class="btn btn-sm grey" href="${files(u.n).asg}" target="_blank" rel="noopener">${icon("clip")}Open</a></td></tr>`).join("")}</tbody>
      </table></div>`;
  },

  syllabus() {
    return `
      <h1>Syllabus</h1>
      <p class="lede"><strong>Operating Systems (PCC-IT503)</strong>, B.Tech Information Technology, Semester 3. Three lectures per week.
      Prerequisite: Computer Organization and Architecture.</p>
      <h2>Objectives</h2>
      <ol>
        <li>Learn how the OS handles processes and threads and their communication.</li>
        <li>Learn how memory is managed in contemporary operating systems.</li>
        <li>Gain knowledge of distributed OS concepts: architecture, mutual exclusion, deadlock detection, agreement protocols.</li>
        <li>Know the components and management of concurrency.</li>
      </ol>
      <h2>Units</h2>
      ${UNITS.map((u) => `<h3><a href="#/unit-${u.n}">Unit ${u.n}: ${esc(u.title)}</a> <span class="note">(${u.lectures} lectures)</span></h3>
        <ul>${u.topics.map((t) => `<li>${md(t)}</li>`).join("")}</ul>`).join("")}
      <h2>Course outcomes</h2>
      <div class="table-wrap"><table><tbody>
        <tr><td>CO1</td><td>Explain the structure of different operating systems and their functions.</td></tr>
        <tr><td>CO2</td><td>Identify processes, threads, and the communication between programs and hardware through system calls.</td></tr>
        <tr><td>CO3</td><td>Analyse CPU scheduling algorithms. Inspect process synchronization and its consequences.</td></tr>
        <tr><td>CO4</td><td>Inspect process synchronization and deadlock.</td></tr>
        <tr><td>CO5</td><td>Apply different memory management schemes.</td></tr>
        <tr><td>CO6</td><td>Analyse file systems, I/O devices, disk scheduling and security vulnerabilities.</td></tr>
      </tbody></table></div>`;
  },

  "how-to-use"() {
    return `
      <h1>How to use these notes</h1>
      <span class="tag">Before class</span>
      <ul>
        <li>Open the unit page and flip through the slides in the viewer. Drag the progress bar to jump; <strong>Skip to summary</strong> shows the key points first.</li>
        <li>Words in <strong>bold</strong> or in the accent colour are the technical terms to learn.</li>
      </ul>
      <span class="tag">After class</span>
      <ul>
        <li>Answer the <strong>Test yourself</strong> questions in the deck without looking back.</li>
        <li>Do the assignment in order. Easy questions check definitions; Hard ones are exam-style numericals and design questions.</li>
        <li>Compare your working with the solution step by step, not only the final number.</li>
      </ul>
      <span class="tag">Presenting or editing</span>
      <ul>
        <li><strong>Slides.pptx</strong> gives the editable deck; the download button inside the viewer saves the PDF you are reading. It opens in PowerPoint, Google Slides, Keynote and LibreOffice Impress.</li>
        <li>Slides fade in by themselves when you present; the PDF shows the final state of each slide.</li>
        <li>Speaker notes in the PPTX hold extra explanation and the answers to the Test yourself questions.</li>
        <li>In the viewer: arrow keys or Page Up / Page Down move between pages; Full screen works on phones too.</li>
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
      <p>Course instructor, course content and assignments: Prof. Sayani Manna. Slides and design: Trideep Sasmal (InsightLegion).</p>
      <p>The slide design takes its cue from MIT 6.033 lecture slides (MIT OpenCourseWare). Photos and some diagrams in the
      slides come from Wikimedia Commons under public-domain or Creative Commons licences; each one is credited on its slide and
      on the last slide of each deck.</p>
      <h3>Meme photos</h3>
      <p>All from Wikimedia Commons, captions added for this course (the captioned versions are shared under the same licence):</p>
      <ul>${UNITS.map((u) => `<li>Unit ${u.n}: ${esc(u.meme.credit)}</li>`).join("")}</ul>
      <h3>Software and fonts</h3>
      <p><a href="https://mozilla.github.io/pdf.js/" rel="noopener">PDF.js</a> (Apache 2.0). Fonts: Libre Caslon Condensed, Archivo,
      Roboto Condensed and Fira Code (SIL Open Font License). All are served from this site; nothing is loaded from other servers.</p>`;
  },

  notfound() {
    return `<h1>Page not found</h1><p><code>Segmentation fault</code>: this address is not mapped. <a href="#/">Back to the course home</a>.</p>
      <p class="note">Some pages are not in any menu. A superuser would know the magic word.</p>`;
  },

  // Hidden page (no menu link): reached by typing "sudo", or by clicking the "Lecturing…" spark in the home-page meme.
  "core-dump"() {
    return {
      html: `
      <h1>Hall of memes</h1>
      <p class="lede"><code>Segmentation fault (core dumped)</code>. You are now reading memory nobody was supposed to read.
      Every meme has its number in the corner, like <code>#u3-07</code>.</p>
      <div class="hall-bar"><div class="chips" role="group" aria-label="Show memes from"></div>
        <button type="button" class="btn btn-sm ghost" id="hall-shuffle">Shuffle</button></div>
      <div class="hall-find"><input type="search" id="hall-q" placeholder="Search: deadlock, paging, group chat, trideep…" aria-label="Search memes by tag or words">
        <div class="tags" id="hall-tags" role="group" aria-label="Topics"></div></div>
      <p class="status" id="hall-status">Loading the core dump…</p>
      <div class="hall" id="hall"></div>
      <dialog class="lb" id="lb" aria-label="Meme">
        <figure><img alt=""><figcaption><span class="lb-t"></span><span class="lb-n"></span></figcaption></figure>
        <div class="lb-bar">
          <button type="button" class="btn btn-sm ghost" data-lb="-1" aria-label="Previous meme">←</button>
          <a class="btn btn-sm yellow" download>Download</a>
          <button type="button" class="btn btn-sm ghost" data-lb="1" aria-label="Next meme">→</button>
          <button type="button" class="btn btn-sm grey" data-lb="x">Close</button>
        </div>
      </dialog>`,
      after: hall,
    };
  },
};

const GROUPS = { me: "Trideep larp", me2: "Trideep larp", unit1: "Unit 1", unit2: "Unit 2", unit3: "Unit 3", unit4: "Unit 4", unit5: "Unit 5", unit6: "Unit 6", general: "Student life", collage: "Cut & paste" };
async function hall() {
  const sig = { signal: pageCtl.signal };
  const grid = $("#hall"), status = $("#hall-status"), chips = $(".hall-bar .chips"), lb = $("#lb");
  let all;
  try {
    all = await (await fetch("memes/index.json", sig)).json();
  } catch (e) {
    if (e.name !== "AbortError") status.textContent = "Could not read the core dump. Try reloading.";
    return;
  }
  const order = Object.keys(GROUPS);
  all.sort((a, b) => order.indexOf(a.group) - order.indexOf(b.group)); // Trideep first, then units, then the rest
  const labels = [...new Set(all.map((m) => GROUPS[m.group] || m.group))];
  let list = all, pick = "All", at = 0;
  const q = $("#hall-q"), cloud = $("#hall-tags");
  const count = {};
  all.forEach((m) => m.tags.forEach((t) => { count[t] = (count[t] || 0) + 1; }));
  cloud.innerHTML = Object.keys(count).sort((a, b) => count[b] - count[a]).slice(0, 22)
    .map((t) => `<button type="button" class="tg">${esc(t)}</button>`).join("");
  chips.innerHTML = ["All", ...labels].map((l) => {
    const n = l === "All" ? all.length : all.filter((m) => (GROUPS[m.group] || m.group) === l).length;
    return `<button type="button" class="chip" aria-pressed="${l === "All"}">${esc(l)} <span>${n}</span></button>`;
  }).join("");
  function show() {
    const words = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    list = all.filter((m) => (pick === "All" || (GROUPS[m.group] || m.group) === pick) &&
      words.every((w) => `${m.id} ${m.title} ${m.alt} ${m.tags.join(" ")}`.toLowerCase().includes(w)));
    status.textContent = list.length ? `${list.length} memes. Tap one to open it.` : "No memes match. Try another tag.";
    cloud.querySelectorAll(".tg").forEach((b) => b.setAttribute("aria-pressed", String(q.value === b.textContent)));
    grid.innerHTML = list.map((m, i) => `<figure class="mm"><button type="button" class="mm-open" data-i="${i}">
      <img src="${m.src}" width="${m.w}" height="${m.h}" loading="lazy" alt="${esc(m.alt)}">
      <span><b>#${esc(m.id)}</b> ${esc(m.title)}</span></button>
      <div class="tags">${m.tags.map((t) => `<button type="button" class="tg">${esc(t)}</button>`).join("")}</div></figure>`).join("");
  }
  function open(i) {
    at = (i + list.length) % list.length;
    const m = list[at], im = $("img", lb);
    im.src = m.src; im.alt = m.alt; im.width = m.w; im.height = m.h;
    $(".lb-t", lb).textContent = m.title;
    $(".lb-n", lb).textContent = `#${m.id} · ${m.tags.join(" · ")}`;
    const a = $("a[download]", lb);
    a.href = m.src; a.setAttribute("download", `${m.id}.webp`);
    if (!lb.open) lb.showModal();
  }
  chips.addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    chips.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c === b)));
    pick = b.firstChild.textContent.trim();
    show();
  });
  $("#hall-shuffle").addEventListener("click", () => {
    all = all.map((m) => [Math.random(), m]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);
    show();
  });
  function byTag(e) { // a tag anywhere filters by it; the same tag again clears the filter
    const t = e.target.closest(".tg");
    if (!t) return false;
    q.value = q.value === t.textContent ? "" : t.textContent;
    show();
    return true;
  }
  grid.addEventListener("click", (e) => { if (byTag(e)) return; const b = e.target.closest(".mm-open"); if (b) open(+b.dataset.i); });
  cloud.addEventListener("click", byTag);
  q.addEventListener("input", show);
  lb.addEventListener("click", (e) => {
    const k = e.target.closest("[data-lb]")?.dataset.lb;
    if (k === "x" || e.target === lb) lb.close();
    else if (k) open(at + +k);
  });
  document.addEventListener("keydown", (e) => {
    if (!lb.open) return;
    if (e.key === "ArrowRight") open(at + 1);
    if (e.key === "ArrowLeft") open(at - 1);
  }, sig);
  show();
}

// typing "sudo" anywhere (outside form fields) opens the hidden page
let typed = "";
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.key.length !== 1) return;
  typed = (typed + e.key.toLowerCase()).slice(-4);
  if (typed === "sudo") { typed = ""; location.hash = "#/core-dump"; }
});

/* ---------- menu (bottom sheet on phones) ---------- */
const side = $("#side"), fab = $("#fab"), scrim = $("#scrim");
const mobile = matchMedia("(max-width: 960px)");
function menu(open) {
  if (!mobile.matches) open = false;
  side.classList.toggle("open", open);
  fab.setAttribute("aria-expanded", open);
  fab.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  document.body.style.overflow = open ? "hidden" : "";
  if (open) {
    scrim.hidden = false;
    requestAnimationFrame(() => scrim.classList.add("show"));
    side.querySelector('[aria-current="page"], a')?.focus({ preventScroll: true });
  } else {
    scrim.classList.remove("show");
    setTimeout(() => { if (!side.classList.contains("open")) scrim.hidden = true; }, 250);
  }
}
fab.addEventListener("click", () => menu(!side.classList.contains("open")));
scrim.addEventListener("click", () => menu(false));
side.addEventListener("click", (e) => e.target.closest("a") && menu(false));
document.addEventListener("keydown", (e) => e.key === "Escape" && side.classList.contains("open") && (menu(false), fab.focus()));
mobile.addEventListener("change", () => menu(false));

/* ---------- reading progress (whole page) ---------- */
const bar = $(".read-progress span");
function readProgress() {
  const max = document.documentElement.scrollHeight - innerHeight;
  bar.style.transform = `scaleX(${max > 0 ? Math.min(1, scrollY / max) : 0})`;
}
addEventListener("scroll", readProgress, { passive: true });
addEventListener("resize", readProgress);

/* ---------- router ---------- */
let current = null; // open PDF loading task, destroyed on navigation
let pageCtl = new AbortController(); // window listeners added by a page; aborted on navigation
function jumpTop() { // scrollTo's "instant" value throws in older Safari; switch smooth scrolling off for a moment instead
  const r = document.documentElement, old = r.style.scrollBehavior;
  r.style.scrollBehavior = "auto"; window.scrollTo(0, 0); r.style.scrollBehavior = old;
}

function route() {
  let h = location.hash.replace(/^#\/?/, "") || "home";
  if (h === "main") { // skip link: keep the page, just move focus
    if ($("#main").children.length > 1) return $("#main").focus();
    h = "home";
  }
  const m = h.match(/^unit-(\d)$/);
  let out = m ? pages.unit(+m[1]) : (pages[h] || pages.notfound)();
  if (typeof out === "string") out = { html: out };
  if (current) { current.destroy(); current = null; }
  pageCtl.abort(); pageCtl = new AbortController();
  if (document.fullscreenElement) document.exitFullscreen?.();
  document.body.classList.remove("viewer-max");
  const main = $("#main");
  main.innerHTML = out.html;
  main.classList.remove("enter");
  void main.offsetWidth; // restart the entrance animation
  main.classList.add("enter");
  document.querySelectorAll(".units a, .extra a").forEach((a) => {
    if (a.getAttribute("href") === `#/${h}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  const t = main.querySelector("h1");
  document.title = `${t ? t.textContent : "Operating Systems"} · PCC-IT503`;
  jumpTop();
  main.focus({ preventScroll: true });
  out.after?.();
  readProgress();
}

/* ---------- PDF viewer ---------- */
function viewer(root, docs) {
  const sig = { signal: pageCtl.signal };
  root.innerHTML = `
    <div class="vbar top">
      <div class="seg" role="group" aria-label="Document">${docs.map((d, i) =>
        `<button type="button" data-i="${i}" aria-pressed="${i === 0}">${d.label}</button>`).join("")}</div>
      <div class="tools">
        <button class="icon-btn" type="button" data-act="out" aria-label="Zoom out" title="Zoom out (−)">${icon("zout")}</button>
        <button class="zoom-val" type="button" data-act="fit" title="Reset zoom">100%</button>
        <button class="icon-btn" type="button" data-act="in" aria-label="Zoom in" title="Zoom in (+)">${icon("zin")}</button>
        <button class="icon-btn" type="button" data-act="full" aria-label="Full screen" title="Full screen" aria-pressed="false">${icon("full")}</button>
        <a class="icon-btn" data-act="dl" href="#" download aria-label="Download" title="Download">${icon("download")}</a>
      </div>
    </div>
    <div class="pages" tabindex="0" aria-label="Document pages"><p class="status">Loading…</p></div>
    <div class="vbar bottom">
      <div class="scrub-wrap">
        <button class="icon-btn" type="button" data-act="prev" aria-label="Previous page">${icon("prev")}</button>
        <input class="scrub" type="range" min="1" max="1" value="1" aria-label="Page">
        <button class="icon-btn" type="button" data-act="next" aria-label="Next page">${icon("next")}</button>
      </div>
      <span class="pct" aria-live="polite">–</span>
      <button class="btn btn-sm yellow jump" type="button" data-act="jump">${icon("skip")}<span></span></button>
    </div>`;
  const box = $(".pages", root), pct = $(".pct", root), dl = $('[data-act="dl"]', root);
  const scrub = $(".scrub", root), jumpBtn = $('[data-act="jump"]', root), zv = $(".zoom-val", root);
  const fullBtn = $('[data-act="full"]', root);
  let doc = null, zoom = 1, slots = [], seen = null, token = 0, which = 0, step = 1, lockUntil = 0;

  async function open(i) {
    const my = ++token;
    which = i;
    root.querySelectorAll(".seg button").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.i === i)));
    dl.href = docs[i].download;
    dl.setAttribute("aria-label", docs[i].dl);
    dl.title = docs[i].dl;
    $("span", jumpBtn).textContent = docs[i].jumpLabel;
    if (current) { current.destroy(); current = null; }
    doc = null;
    seen?.disconnect();
    slots = [];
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
    scrub.max = doc.numPages;
    await layout();
  }

  async function layout() {
    const d = doc;
    const first = await d.getPage(1);
    if (d !== doc) return;
    const vp = first.getViewport({ scale: 1 });
    const cs = getComputedStyle(box);
    const fit = Math.min(box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), 1400);
    const width = Math.max(160, Math.round(fit * zoom));
    const height = Math.round((width * vp.height) / vp.width);
    seen?.disconnect();
    box.innerHTML = "";
    slots = [];
    for (let p = 1; p <= d.numPages; p++) {
      const s = document.createElement("div");
      s.className = "page";
      s.style.width = `${width}px`;
      s.style.height = `${height}px`;
      s.dataset.p = p;
      box.append(s);
      slots.push(s);
    }
    step = height + parseFloat(cs.rowGap || 16);
    zv.textContent = `${Math.round(zoom * 100)}%`;
    // draw pages near the view; free the canvases of pages far away (phones run out of canvas memory)
    seen = new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? draw(e.target) : drop(e.target))),
      { root: box, rootMargin: "1200px 0px" });
    slots.forEach((s) => seen.observe(s));
    update();
  }

  async function draw(slot) {
    if (slot.dataset.done || !doc) return;
    slot.dataset.done = "1";
    const d = doc;
    const page = await d.getPage(+slot.dataset.p);
    if (d !== doc || !slot.isConnected || !slot.dataset.done) return;
    const base = page.getViewport({ scale: 1 });
    const scale = (slot.clientWidth / base.width) * Math.min(window.devicePixelRatio || 1, 2);
    const vp = page.getViewport({ scale });
    const c = document.createElement("canvas");
    c.width = Math.floor(vp.width);
    c.height = Math.floor(vp.height);
    c.setAttribute("role", "img");
    c.setAttribute("aria-label", `Page ${slot.dataset.p}`);
    try {
      await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
    } catch (e) { delete slot.dataset.done; return; }
    if (!slot.isConnected || !slot.dataset.done) return;
    slot.replaceChildren(c);
    slot.classList.add("ready");
  }

  function drop(slot) {
    if (!slot.dataset.done) return;
    delete slot.dataset.done;
    const c = slot.querySelector("canvas");
    if (c) { c.width = c.height = 0; c.remove(); }
    slot.classList.remove("ready");
  }

  // the page under a line 30% down the view; near the end the last pages cannot reach the top
  const pageNow = () => (slots.length ? Math.min(slots.length, Math.max(1, Math.floor((box.scrollTop + box.clientHeight * 0.3) / step) + 1)) : 1);
  function show(p) {
    if (!doc) return;
    const n = doc.numPages, percent = Math.round((p / n) * 100);
    pct.innerHTML = `${percent}% <span class="of">· ${p} / ${n}</span>`;
    scrub.value = p;
    scrub.style.setProperty("--p", `${((p - 1) / Math.max(1, n - 1)) * 100}%`);
    scrub.setAttribute("aria-valuetext", `Page ${p} of ${n}, ${percent} percent`);
  }
  const update = () => { if (Date.now() > lockUntil) show(pageNow()); };
  function go(p, smooth = true) {
    if (!slots.length) return;
    p = Math.min(slots.length, Math.max(1, p));
    const top = slots[p - 1].offsetTop - slots[0].offsetTop;
    if (smooth) box.scrollTo({ top, behavior: "smooth" });
    else box.scrollTop = top;
    show(p);
    lockUntil = Date.now() + (smooth ? 900 : 100); // keep the target page shown while the smooth scroll runs
  }
  function setZoom(z) {
    const p = +scrub.value || 1;
    zoom = Math.min(3, Math.max(0.5, z));
    if (doc) layout().then(() => go(p, false));
  }
  function setMax(on) { // fallback "full screen" where the Fullscreen API is missing (iPhone Safari)
    root.classList.toggle("max", on);
    document.body.classList.toggle("viewer-max", on);
    fullBtn.setAttribute("aria-pressed", String(on));
    relayout();
  }

  box.addEventListener("scroll", update, { passive: true });
  scrub.addEventListener("input", () => go(+scrub.value, false));
  root.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.i !== undefined) return open(+b.dataset.i);
    const a = b.dataset.act;
    if (a === "prev") go(+scrub.value - 1);
    if (a === "next") go(+scrub.value + 1);
    if (a === "jump") go(docs[which].jump);
    if (a === "in") setZoom(zoom * 1.25);
    if (a === "out") setZoom(zoom / 1.25);
    if (a === "fit") setZoom(1);
    if (a === "full") {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (root.classList.contains("max")) setMax(false);
      else if (root.requestFullscreen) root.requestFullscreen().catch(() => setMax(true));
      else setMax(true);
    }
  });
  box.addEventListener("keydown", (e) => {
    const k = { ArrowRight: 1, PageDown: 1, ArrowDown: 0, ArrowLeft: -1, PageUp: -1 }[e.key];
    if (k) { go(+scrub.value + k); e.preventDefault(); }
    if (e.key === "+" || e.key === "=") { setZoom(zoom * 1.25); e.preventDefault(); }
    if (e.key === "-") { setZoom(zoom / 1.25); e.preventDefault(); }
    if (e.key === "0") { setZoom(1); e.preventDefault(); }
  });
  let rt;
  function relayout() {
    clearTimeout(rt);
    rt = setTimeout(() => { if (doc && root.isConnected) { const p = +scrub.value || 1; layout().then(() => go(p, false)); } }, 200);
  }
  addEventListener("resize", relayout, sig);
  document.addEventListener("fullscreenchange", () => {
    fullBtn.setAttribute("aria-pressed", String(document.fullscreenElement === root));
    relayout();
  }, sig);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && root.classList.contains("max")) setMax(false); }, sig);
  open(0);
}

/* ---------- "who made this" card behind the name in the footer ---------- */
const who = $(".who"), whoBtn = $(".who-name"), whoPop = $(".who-pop");
function whoFill() { // built on first use, so the photo is not downloaded until someone asks for it
  if (whoPop.firstElementChild) return;
  whoPop.innerHTML = `<div class="who-card"><button type="button" class="who-close" aria-label="Close">×</button>${selfMeme("pop")}</div>`;
  $(".who-close", whoPop).addEventListener("click", (e) => { e.stopPropagation(); whoOpen(false); whoBtn.blur(); });
}
function whoOpen(on) { if (on) whoFill(); who.classList.toggle("open", on); whoBtn.setAttribute("aria-expanded", String(on)); }
who.addEventListener("mouseenter", whoFill);
who.addEventListener("focusin", whoFill);
whoBtn.addEventListener("click", () => whoOpen(!who.classList.contains("open")));
document.addEventListener("click", (e) => { if (!who.contains(e.target)) whoOpen(false); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && (who.classList.contains("open") || who.matches(":hover, :focus-within"))) { whoOpen(false); whoBtn.blur(); } });

/* ---------- start ---------- */
$("#unit-nav").innerHTML = UNITS.map(
  (u) => `<a href="#/unit-${u.n}"><span class="n">Unit ${u.n}</span>${esc(u.title)}</a>`
).join("");
addEventListener("hashchange", route);
route();
