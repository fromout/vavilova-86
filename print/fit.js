// Each source section has a stable anchor. Fit images before changing the type size.
function fitBook() {
  for (const page of document.querySelectorAll(".sheet")) {
    const area = page.querySelector(".area");
    const content = page.querySelector(".content");
    const catalog = /^v19-p(6[3-9]|7[0-4])$/.test(page.id);
    page.classList.toggle("catalog", catalog);
    let imageHeight = page.classList.contains("wide") ? 81 : 112;
    const fits = () => content.offsetHeight <= area.clientHeight - 1;
    content.style.transform = "";
    content.style.removeProperty("font-size");
    page.style.removeProperty("--textsize");
    page.style.setProperty("--imgheight", imageHeight + "mm");
    if (content.querySelector("img")) {
      while (!fits() && imageHeight > 40) {
        imageHeight -= 3;
        page.style.setProperty("--imgheight", imageHeight + "mm");
      }
    }
    let size = parseFloat(getComputedStyle(content).fontSize) * .75;
    while (!fits() && size > 9.35) {
      size -= .25;
      content.style.fontSize = size + "pt";
    }
    const scale = Math.min(1, (area.clientHeight - 1) / content.offsetHeight);
    content.style.transform = "scale(" + scale + ")";
    if (scale < .9 && !page.querySelector(".overflow")) {
      const notice = document.createElement("span");
      notice.className = "overflow";
      notice.textContent = "LAYOUT_OVERFLOW " + page.id;
      page.querySelector("footer").append(notice);
    }
  }
}
function prepareMaps() {
  const content = document.querySelector("#v19-p10 .content");
  const headings = Array.from(content.querySelectorAll("h3"));
  if (!headings.length) return;
  const grid = document.createElement("div");
  grid.className = "street-notes";
  headings[0].before(grid);
  for (const heading of headings) {
    const entry = document.createElement("div");
    const paragraph = heading.nextElementSibling;
    grid.append(entry);
    entry.append(heading);
    if (paragraph && paragraph.tagName === "P") entry.append(paragraph);
  }
}
prepareMaps();
window.addEventListener("load", fitBook);
window.addEventListener("beforeprint", fitBook);
