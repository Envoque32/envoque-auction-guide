/* Auction Guide interactions. Stage 1 = faithful replica plus working navigation only.
   Toys and interactive moments come in the journey microsite (stage 2). */
(function () {
  "use strict";
  /* Printed Contents (p3): title -> spread. Titles are matched exactly as printed. */
  const ORDER = ["The Meaning of Ènvoque", "Welcome to Ènvoque", "Meet Your Auction Journey", "NSW Auction Process", "Get Ready to Purchase: The Fundamentals", "How to Buy at Auction", "Dealing with Agents, Vendors, Auctioneers", "Tools & Tips for Auction Buyers", "Buyer Myth Busters", "Buyer Power Moves", "Auction Day Checklist", "Types of Auctions", "After the Hammer Falls", "Emotional Survival Tips", "Jargon & Lingo", "Jargon & Lingo: Auction Specific"];
  const TITLE = {
 "The Meaning of Ènvoque": "meaning",
 "Welcome to Ènvoque": "welcome",
 "Meet Your Auction Journey": "journey",
 "NSW Auction Process": "process",
 "Get Ready to Purchase: The Fundamentals": "fundamentals",
 "How to Buy at Auction": "how-to-buy",
 "Dealing with Agents, Vendors, Auctioneers": "how-to-buy/2",
 "Tools & Tips for Auction Buyers": "tools",
 "Buyer Myth Busters": "myths",
 "Buyer Power Moves": "power-moves",
 "Auction Day Checklist": "power-moves/2",
 "Types of Auctions": "types",
 "After the Hammer Falls": "after-hammer",
 "Emotional Survival Tips": "survival",
 "Jargon & Lingo": "jargon",
 "Jargon & Lingo: Auction Specific": "jargon-auction"
};
  /* Print: Contents lists Tools & Tips on 16 but it begins on 17 (p16 is an image page), so the folio is linked by position. Dealing with (p15) shares a spread with How to Buy (p14); Auction Day Checklist (p21) shares a spread with Buyer Power Moves (p20). */
  function wire() {
    /* desktop: one spread card; phone: the contents list sits on the second page card */
    const cards = [...document.querySelectorAll("#sp-contents, #sp-contents-2")];
    const lines = cards.flatMap(sp => sp.dataset.wired ? [] : (sp.dataset.wired = "1", [...sp.querySelectorAll(".ln")]));
    if (!lines.length) return;
    const goto = id => { location.hash = id; };
    /* folios are the numeric lines in the contents column, in print order top to bottom */
    const nums = lines.filter(el => /^\d+$/.test(el.textContent.trim())).sort((a, b) => a.offsetTop - b.offsetTop);
    nums.forEach((el, i) => { if (ORDER[i]) el.dataset.to = TITLE[ORDER[i]]; });
    lines.forEach(el => {
      const t = el.textContent.trim();
      const id = TITLE[t] || el.dataset.to;
      if (!id) return;
      el.style.cursor = "pointer"; el.setAttribute("role", "link"); el.setAttribute("tabindex", "0");
      el.addEventListener("click", () => goto(id));
      el.addEventListener("keydown", e => { if (e.key === "Enter") goto(id); });
    });
  }
  document.addEventListener("DOMContentLoaded", () => setTimeout(wire, 400));
  document.addEventListener("spread:change", wire);
  addEventListener("resize", () => setTimeout(wire, 400));
})();
