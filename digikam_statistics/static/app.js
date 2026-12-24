import { area, bars, columns, h, heatmap, hideTip, map, number, percent, segments, table } from "./charts.js";

const TABS = [["overview", "Überblick"], ["faces", "Gesichter"], ["people", "Personen"], ["family", "Familie"], ["special", "Besondere Tage"], ["time", "Zeit"],
  ["places", "Orte"], ["camera", "Kamera & Dateien"], ["organize", "Ordnung"], ["links", "Gramps verknüpfen"]];
const MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const DAYS = { Mo: "Montag", Di: "Dienstag", Mi: "Mittwoch", Do: "Donnerstag", Fr: "Freitag", Sa: "Samstag", So: "Sonntag" };
const LABELS = { Red: "Rot", Orange: "Orange", Yellow: "Gelb", Green: "Grün", Blue: "Blau", Magenta: "Magenta", Gray: "Grau",
  Black: "Schwarz", White: "Weiß", Rejected: "Abgelehnt", Pending: "Ausstehend", Accepted: "Angenommen" };
const FACES = [
  { key: "confirmed", label: "bestätigt", color: "var(--s1)" },
  { key: "unconfirmed", label: "unbestätigter Vorschlag", color: "var(--s2)" },
  { key: "unknown", label: "unbekannt", color: "var(--s3)" }];

const main = document.getElementById("main");
let state, view = 0;

// --- Hilfen ---

async function api(path, body) {
  const response = await fetch(`api/${path}`, body && {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error ?? "Unbekannter Fehler");
  return data;
}

const day = iso => iso ? iso.split("-").reverse().join(".") : "–";
const month = l => MONTHS[l - 1];
const plural = (n, one, many) => `${number.format(n)} ${n === 1 ? one : many}`;
const decimal = (v, digits = 1) => v.toLocaleString("de-DE", { maximumFractionDigits: digits });

function size(bytes) {
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (bytes >= 1000 && i < units.length - 1) { bytes /= 1000; i++; }
  return `${decimal(bytes, i > 2 ? 1 : 0)} ${units[i]}`;
}

function duration(seconds) {
  if (seconds < 60) return `${Math.round(seconds)} s`;
  const minutes = Math.round(seconds / 60);
  return minutes < 60 ? `${minutes} min` : `${number.format(Math.floor(minutes / 60))} h ${minutes % 60} min`;
}

function route() {
  const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
  const [page, id] = path.split("/");
  return { page: page || "overview", id, query: new URLSearchParams(query) };
}

/** Verweis, der die aktuellen Filter mitnimmt. */
function to(page, change = {}) {
  const { query } = route();
  for (const [key, value] of Object.entries(change)) value === "" || value == null ? query.delete(key) : query.set(key, value);
  return `#/${page}${query.size ? `?${query}` : ""}`;
}

const personLink = row => row.person != null ? to(`person/${row.person}`) : null;
const yearLink = row => to(route().page + (route().id ? `/${route().id}` : ""), { from: row.label, to: row.label });

const grid = (...cards) => h("div", { class: "grid" }, cards);

/** Karte mit umschaltbarer Tabellenansicht. data: [rows, cols] */
function card(title, sub, content, { data, wide, third } = {}) {
  const node = h("section", { class: `card${wide ? " wide" : third ? " third" : ""}` });
  const holder = h("div", {}, content);
  const head = h("div", { class: "head" }, h("div", {}, h("h2", {}, title), sub && h("p", { class: "sub" }, sub)));
  if (data) {
    let twin;
    const button = h("button", { type: "button", class: "plain", "aria-pressed": "false", "aria-label": `${title}: als Tabelle zeigen`, onclick: () => {
      twin = twin ? null : table(...data);
      hideTip();
      holder.replaceChildren(twin ?? content);
      button.textContent = twin ? "Diagramm" : "Tabelle";
      button.setAttribute("aria-pressed", String(!!twin));
    } }, "Tabelle");
    head.append(button);
  }
  node.append(head, holder);
  return node;
}

/** Mehrere Karten übereinander in einer halben Spalte. */
const stack = (...cards) => h("div", { class: "stack" }, cards);

const NOTHING = () => h("p", { class: "empty" }, "Dazu gibt es in dieser Auswahl keine Daten.");
const has = rows => rows.some(r => r.value);

function barCard(title, sub, rows, options = {}) {
  const { unit = "Fotos", name = "Name", format, wide, third } = options;
  const extra = options.columns ?? [];
  const chart = has(rows) ? bars(rows, { label: title, unit, format, go: options.go, long: options.long }) : NOTHING();
  return card(title, sub, chart, { wide, third, data: has(rows) && [rows,
    [{ key: "label", label: name }, { key: "value", label: unit, numeric: true, format }, ...extra]] });
}

function columnCard(title, sub, rows, options = {}) {
  const { unit = "Fotos", name = "Jahr", series, wide, third, go } = options;
  const filled = rows.some(r => (series ?? [{ key: "value" }]).some(s => r[s.key]));
  return card(title, sub, filled ? columns(rows, { label: title, unit, series, go }) : NOTHING(), { wide, third, data: filled && [rows,
    [{ key: "label", label: name, cell: r => r.title ?? r.label }, ...(series ?? [{ key: "value", label: unit }]).map(s => ({ key: s.key, label: s.label, numeric: true }))]] });
}

function heatCard(title, sub, data, options = {}) {
  const { wide, name = "", ...rest } = options;
  const filled = data.values.flat().some(Boolean);
  const title2 = options.columnTitle ?? (c => c), rowTitle = options.rowTitle ?? (r => r);
  return card(title, sub, filled ? heatmap(data, { label: title, ...rest }) : NOTHING(), { wide, data: filled && [
    data.rows.map((r, i) => ({ name: rowTitle(r), ...Object.fromEntries(data.values[i].map((v, j) => [`c${j}`, v])) })),
    [{ key: "name", label: name }, ...data.columns.map((c, j) => ({ key: `c${j}`, label: title2(c), numeric: true }))]] });
}

const tile = (label, value, note, hero) => h("div", { class: `tile${hero ? " hero" : ""}` },
  h("div", { class: "label" }, label), h("div", { class: "value" }, value), note && h("div", { class: "note" }, note));
const tiles = (...items) => h("section", { class: "card wide" }, h("div", { class: "tiles" }, items));

const seasonRows = rows => rows.map(r => ({ ...r, label: month(r.label).slice(0, 3), title: month(r.label) }));

// --- Fotos ---

/** Vorschaubild; öffnet das Original. Was der Browser nicht zeigen kann, bleibt als Dateiname stehen. */
function shot(photo, caption) {
  const name = photo.path.split("/").at(-1);
  const blank = text => h("div", { class: "shot blank", title: photo.path }, h("span", {}, text), h("span", { class: "file" }, name));
  if (photo.kind !== "photo") return blank(photo.kind === "video" ? "Video" : "Audio");
  const link = h("a", { class: "shot", href: `api/photo/${photo.id}`, target: "_blank", rel: "noopener", title: photo.path },
    h("img", { loading: "lazy", decoding: "async", src: `api/photo/${photo.id}`, alt: `${caption}, ${name}`,
      onerror: () => link.replaceWith(blank("Keine Vorschau")) }));
  return link;
}

/** Besondere Tage mit ihren Fotos, je sechs auf einmal. */
function events(rows) {
  const list = h("ul", { class: "events" }), more = h("div", { class: "actions" });
  let shown = 0;
  const item = e => {
    const names = e.persons.map(p => p.name).join(" & "), caption = `${e.title} ${names} am ${day(e.date)}`;
    const shots = h("div", { class: "shots" }, e.photos.slice(0, 6).map(p => shot(p, caption)));
    const rest = e.photos.slice(6);
    if (rest.length) {
      const button = h("button", { type: "button", class: "shot", "aria-label": `${plural(rest.length, "weiteres Foto", "weitere Fotos")}: ${caption}`,
        onclick: () => button.replaceWith(...rest.map(p => shot(p, caption))) }, `+ ${number.format(rest.length)}`);
      shots.append(button);
    }
    return h("li", {}, h("div", {}, h("h3", {}, e.title),
      h("div", {}, e.persons.flatMap((p, i) => [i ? " & " : "", p.person != null ? h("a", { href: personLink(p) }, p.name) : p.name])),
      h("div", { class: "sub" }, `${day(e.date)} · ${plural(e.photos.length, "Aufnahme", "Aufnahmen")}`)), shots);
  };
  const next = () => {
    list.append(...rows.slice(shown, shown += 6).map(item));
    more.replaceChildren(...shown < rows.length ? [h("button", { type: "button", onclick: next }, "Weitere anzeigen"),
      h("span", { class: "sub" }, `${number.format(shown)} von ${number.format(rows.length)}`)] : []);
  };
  next();
  return h("div", {}, list, more);
}

// --- Seiten ---

const pages = {
  overview(d) {
    const range = d.first ? `${day(d.first)} bis ${day(d.last)}` : "ohne Datum";
    return grid(
      tiles(tile("Aufnahmen", number.format(d.total), range, true),
        tile("Fotos", number.format(d.photos)),
        tile("Videos", number.format(d.videos), d.video_seconds ? `${duration(d.video_seconds)} Laufzeit` : null),
        tile("Speicherplatz", size(d.bytes), d.total ? `im Mittel ${size(d.bytes / d.total)}` : null),
        tile("Personen", number.format(d.persons), plural(d.faces, "Gesicht erkannt", "Gesichter erkannt")),
        tile("Tage mit Aufnahmen", number.format(d.active_days), `${decimal(d.per_active_day)} Aufnahmen je Tag`),
        tile("Alben", number.format(d.albums))),
      columnCard("Aufnahmen pro Jahr", "Klick auf ein Jahr filtert darauf", d.years, { wide: true, go: yearLink, series: [
        { key: "photo", label: "Fotos", color: "var(--s1)" }, { key: "video", label: "Videos und Audio", color: "var(--s2)" }] }),
      barCard("Häufigste Personen", "Fotos mit bestätigter Person", d.top_persons, { go: personLink }),
      barCard("Wie vollständig sind die Angaben?", "Anteil der Aufnahmen mit der jeweiligen Angabe",
        d.completeness.map(r => ({ ...r, value: r.share, extra: [{ value: number.format(r.value), label: "Aufnahmen" }], count: r.value })),
        { format: percent, unit: "Anteil", name: "Angabe", columns: [{ key: "count", label: "Aufnahmen", numeric: true }] }));
  },

  faces(d) {
    const k = d.kinds, total = k.confirmed + k.unconfirmed + k.unknown;
    const parts = [...FACES.map(f => ({ ...f, value: k[f.key] })), { label: "ignoriert", value: k.ignored, color: "var(--ink-2)" }];
    return grid(
      tiles(tile("Gesichter", number.format(total), k.ignored ? `dazu ${number.format(k.ignored)} ignorierte` : null, true),
        tile("Personen mit Namen", number.format(d.persons)),
        tile("Aufnahmen mit Menschen", number.format(d.with_faces), `${percent(d.total ? d.with_faces / d.total : 0)} der Auswahl`),
        tile("Nach Gesichtern durchsucht", percent(d.pictures ? d.scanned / d.pictures : 0), `${number.format(d.scanned)} von ${number.format(d.pictures)} Fotos`),
        tile("Ohne Gesichtsrahmen benannt", number.format(d.tagged_only), "Person nur als Stichwort vergeben")),
      card("Stand der Gesichtserkennung", "Wie viele gefundene Gesichter schon einen Namen haben",
        total + k.ignored ? segments(parts, { label: "Stand der Gesichtserkennung" }) : NOTHING(),
        { wide: true, data: [parts, [{ key: "label", label: "Stand" }, { key: "value", label: "Gesichter", numeric: true }]] }),
      barCard("Personen nach Anzahl der Fotos", "Die 25 häufigsten, Klick öffnet die Person", d.top, { go: personLink }),
      stack(
        columnCard("Menschen pro Aufnahme", "Benannte und unbenannte zusammen, ohne ignorierte", d.crowd, { name: "Menschen", wide: true }),
        columnCard("Neue Gesichter im Lauf der Jahre", "Jahr des ersten Fotos einer Person", d.first_seen, { unit: "Personen", wide: true }),
        columnCard("Gesichtsgröße", "Anteil des Gesichts an der Bildfläche", d.sizes, { unit: "Gesichter", name: "Bildanteil", wide: true })),
      heatCard("Wer war wann im Bild?", "Fotos je Person und Jahr", d.presence, { wide: true, name: "Person", go: i => to(`person/${d.presence.persons[i]}`) }),
      columnCard("Gesichter pro Jahr", "Zeigt, in welchen Jahrgängen noch Namen fehlen", d.per_year, { wide: true, unit: "Gesichter", series: FACES, go: yearLink }),
      heatCard("Wer mit wem?", "Gemeinsame Fotos der zwölf häufigsten Personen", d.matrix, { name: "Person", slant: true }),
      barCard("Häufigste Paare", "Zwei Personen auf demselben Foto", d.pairs, { long: true, name: "Paar" }),
      card("Größte Gruppenbilder", null, d.groups.length ? table(d.groups, [
        { key: "value", label: "Menschen", numeric: true }, { key: "date", label: "Datum", format: day },
        { key: "path", label: "Foto", path: true }, { key: "persons", label: "Benannt", format: p => p.join(", ") || "–" }]) : NOTHING(), { wide: true }),
      d.suggested.length ? barCard("Offene Vorschläge", "Unbestätigte Gesichter je vorgeschlagener Person", d.suggested, { unit: "Gesichter" }) : null);
  },

  people(d) {
    const linked = d.rows.some(r => r.gramps);
    const cols = [
      { key: "name", label: "Person", cell: r => h("a", { href: personLink(r) }, r.name) },
      ...(linked ? [{ key: "relation", label: "Verwandtschaft", cell: r => r.relation ?? (r.gramps ? "verknüpft" : "–") }] : []),
      { key: "photos", label: "Fotos", numeric: true }, { key: "days", label: "Tage", numeric: true },
      { key: "first", label: "Erstes Foto", format: day }, { key: "last", label: "Letztes Foto", format: day },
      { key: "alone", label: "Allein im Bild", numeric: true, format: percent },
      { key: "face_share", label: "Gesichtsgröße", numeric: true, format: percent },
      { key: "rating", label: "Ø Bewertung", numeric: true, format: v => decimal(v) }];
    const holder = h("div");
    const show = text => holder.replaceChildren(table(
      d.rows.filter(r => `${r.name} ${r.gramps ?? ""}`.toLocaleLowerCase("de").includes(text.toLocaleLowerCase("de"))), cols, { sortable: true, tall: true }));
    show("");
    return grid(h("section", { class: "card wide" },
      h("div", { class: "head" }, h("div", {}, h("h2", {}, plural(d.rows.length, "Person", "Personen")),
        h("p", { class: "sub" }, "Spaltenköpfe sortieren. Gesichtsgröße ist der mittlere Anteil an der Bildfläche.")),
      h("input", { type: "search", placeholder: "Name suchen", "aria-label": "Name suchen", oninput: e => show(e.target.value) })), holder));
  },

  person(d) {
    const g = d.gramps;
    const relatives = (title, rows) => rows.length ? h("div", {}, h("h3", {}, title), h("ul", {}, rows.map(r => h("li", {},
      r.person != null ? h("a", { href: personLink(r) }, r.name) : r.name,
      h("div", { class: "sub" }, [r.life, r.photos ? `${plural(r.photos, "Foto", "Fotos")}, davon ${number.format(r.together)} gemeinsam` : "keine Fotos"].filter(Boolean).join(" · ")))))) : null;
    return grid(
      h("section", { class: "card wide" },
        h("div", { class: "head" }, h("div", {}, h("h2", {}, d.name),
          g ? h("p", { class: "sub" }, ["In Gramps: ", g.name, ` [${g.id}] `, g.life, g.relation ? ` · ${g.relation}` : ""].join(""))
            : state.gramps ? h("p", { class: "sub" }, "Noch nicht mit dem Stammbaum verknüpft. ", h("a", { href: to("links") }, "Verknüpfen")) : null),
        h("a", { href: to("people") }, "Alle Personen")),
        h("div", { class: "tiles" },
          tile("Fotos", number.format(d.photos), d.rank ? `Platz ${d.rank} von ${d.of}` : null, true),
          tile("Anteil an der Auswahl", percent(d.share)),
          tile("Erstes Foto", day(d.first?.date), d.first?.path), tile("Letztes Foto", day(d.last?.date), d.last?.path),
          tile("Tage mit Fotos", number.format(d.days), d.gap ? `längste Lücke ${plural(d.gap.days, "Tag", "Tage")}` : null),
          tile("Allein im Bild", number.format(d.alone)),
          g?.covered && tile("Lebensjahre mit Fotos", `${g.covered.years} von ${g.covered.of}`))),
      g && [g.parents, g.partners, g.siblings, g.children].some(x => x.length) ? card("Engste Familie", "Aus dem Stammbaum, mit Fotozahlen aus digiKam",
        h("div", { class: "kin" }, relatives("Eltern", g.parents), relatives("Partner", g.partners), relatives("Geschwister", g.siblings), relatives("Kinder", g.children)), { wide: true }) : null,
      g?.events.length ? card("Besondere Tage", "Fotos vom eigenen Geburtstag, Hochzeitstag und Ähnlichem", events(g.events), { wide: true }) : null,
      columnCard("Fotos pro Jahr", null, d.years, { go: yearLink }),
      g?.ages.length ? columnCard("Fotos nach Lebensalter", "Alter in Jahren laut Stammbaum", g.ages, { name: "Alter" })
        : columnCard("Fotos im Jahreslauf", null, seasonRows(d.season), { name: "Monat" }),
      barCard("Am häufigsten zusammen mit", null, d.companions.map(r => ({ ...r, extra: r.note ? [{ value: r.note, label: "laut Stammbaum" }] : [] })),
        { go: personLink, unit: "gemeinsame Fotos", columns: d.companions.some(r => r.note) ? [{ key: "note", label: "Verwandtschaft" }] : [] }),
      barCard("Alben", null, d.albums, { name: "Album" }),
      barCard("Länder", "Aus GPS-Positionen", d.countries, { name: "Land" }),
      barCard("Tage mit den meisten Fotos", null, d.top_days.map(r => ({ ...r, label: day(r.label) })), { name: "Tag" }));
  },

  family(d) {
    if (!d.connected) return grid(card("Noch kein Stammbaum verbunden",
      "Mit einer Gramps-Datei zeigt diese Seite Fotos nach Verwandtschaft, Lebensalter und Generation.",
      h("a", { href: to("links") }, "Stammbaum verbinden"), { wide: true }));
    if (!d.linked) return grid(card("Noch niemand verknüpft",
      `Der Stammbaum mit ${plural(d.tree.persons, "Person", "Personen")} ist geladen. Jetzt fehlt die Zuordnung zu den digiKam-Personen.`,
      h("a", { href: to("links") }, "Personen verknüpfen"), { wide: true }));
    const name = d.home?.name;
    return grid(
      tiles(tile("Fotos mit Familie", number.format(d.family_photos), `${percent(d.total ? d.family_photos / d.total : 0)} der Auswahl`, true),
        tile("Verknüpfte Personen", `${number.format(d.linked)} von ${number.format(d.digikam_persons)}`, "aus digiKam"),
        tile("Stammbaum mit Fotos", `${number.format(d.with_photos)} von ${number.format(d.tree.persons)}`, "Personen aus Gramps"),
        tile("Generationen auf einem Foto", number.format(d.max_generations), "höchstens"),
        tile("An besonderen Tagen", number.format(d.special_photos), h("a", { href: to("special") }, "Geburtstage, Hochzeiten …")),
        tile("Ausgangsperson", name ?? "–", h("a", { href: to("links") }, "ändern"))),
      stack(name ? barCard(`Verwandtschaft von ${name}`, "Fotos je Person, Klick öffnet die Person", d.relations.map(r => ({ ...r, label: `${r.label} · ${r.note}`,
        extra: [{ value: number.format(r.with_home), label: `gemeinsam mit ${name}` }] })),
        { go: personLink, long: true, columns: [{ key: "with_home", label: "Gemeinsam", numeric: true }] }) : null,
        barCard("Paare", "Gemeinsame Fotos", d.couples, { long: true, name: "Paar", columns: [
          { key: "wedding", label: "Hochzeit" }, { key: "first", label: "Erstes gemeinsames Foto", format: day }] })),
      stack(d.generations.length ? barCard("Fotos nach Generation", `Aus Sicht von ${name}`, d.generations, { name: "Generation" }) : null,
        barCard("Wer ist zusammen im Bild?", "Fotos, auf denen die Beziehung vorkommt", d.together, { name: "Beziehung" }),
        barCard("Nach Geburtsnamen", "Summe der Fotos aller Personen dieses Namens", d.surnames, { name: "Name" })),
      columnCard("Lebensalter auf den Fotos", "Jede abgebildete Person zählt einzeln", d.ages, { name: "Alter", unit: "Abbildungen" }),
      columnCard("Stammbaum nach Geburtsjahrzehnt", "Von wem gibt es Fotos, von wem nicht?", d.decades, { name: "Jahrzehnt", unit: "Personen", series: [
        { key: "with", label: "mit Fotos", color: "var(--s1)" }, { key: "without", label: "ohne Fotos", color: "var(--s2)" }] }),
      card("Mehrere Generationen auf einem Foto", "Längste Linie direkter Nachkommen im Bild", d.chains.length ? table(d.chains, [
        { key: "value", label: "Generationen", numeric: true }, { key: "date", label: "Datum", format: day },
        { key: "path", label: "Foto", cell: r => [r.path, h("div", { class: "sub" }, r.persons.join(", "))], path: true }]) : NOTHING()),
      card("Vom jüngsten zum ältesten Bild", "Lebensalter auf den Fotos", d.extremes.length ? table(d.extremes, [
        { key: "name", label: "Person", cell: r => h("a", { href: personLink(r) }, r.name) }, { key: "youngest", label: "Jüngstes Alter", numeric: true },
        { key: "oldest", label: "Höchstes Alter", numeric: true }, { key: "photos", label: "Fotos", numeric: true }], { sortable: true }) : NOTHING()),
      d.missing.length ? card("Nahe Verwandte ohne Foto", `Aus Sicht von ${name}`, table(d.missing, [
        { key: "name", label: "Person", cell: r => [r.name, r.life && h("div", { class: "sub" }, r.life)] }, { key: "relation", label: "Verwandtschaft" },
        { key: "linked", label: "Status", cell: r => r.linked ? "keine Fotos in der Auswahl" : "nicht verknüpft" }])) : null,
      d.birthdays.length ? card("Nächste Geburtstage", "In den kommenden 60 Tagen", table(d.birthdays, [
        { key: "date", label: "Tag", format: day }, { key: "name", label: "Person", cell: r => h("a", { href: personLink(r) }, r.name) },
        { key: "age", label: "wird", numeric: true }, { key: "photos", label: "Fotos", numeric: true }])) : null,
      d.conflict_count ? card("Unstimmige Daten", `${plural(d.conflict_count, "Aufnahme liegt", "Aufnahmen liegen")} vor der Geburt oder nach dem Tod. Meist ist das Aufnahmedatum ein Scandatum oder das Gesicht falsch zugeordnet.`,
        table(d.conflicts, [{ key: "name", label: "Person", cell: r => [r.name, h("div", { class: "sub" }, r.life)] },
          { key: "date", label: "Aufnahme", format: day }, { key: "path", label: "Foto", path: true }]), { wide: true }) : null);
  },

  special(d) {
    if (!d.connected) return grid(card("Noch kein Stammbaum verbunden",
      "Geburtstage, Hochzeiten und andere besondere Tage kommen aus Gramps.", h("a", { href: to("links") }, "Stammbaum verbinden"), { wide: true }));
    if (!d.linked) return grid(card("Noch niemand verknüpft",
      "Damit die App weiß, wessen Geburtstag es ist, müssen die digiKam-Personen dem Stammbaum zugeordnet sein.",
      h("a", { href: to("links") }, "Personen verknüpfen"), { wide: true }));
    const count = kind => d.kinds.find(k => k.label === kind)?.value ?? 0;
    const holder = h("div");
    const show = kind => holder.replaceChildren(events(d.events.filter(e => !kind || e.kind === kind)));
    show("");
    return grid(
      tiles(tile("Fotos an besonderen Tagen", number.format(d.total), "mit der Person, um deren Tag es geht", true),
        tile("Am Geburtstag", number.format(count("Geburtstag"))),
        tile("Hochzeit und Hochzeitstage", number.format(count("Hochzeit") + count("Hochzeitstag"))),
        tile("Verschiedene Tage", number.format(d.days)),
        tile("Taggenau bekannter Geburtstag", `${number.format(d.exact)} von ${number.format(d.relatives)}`, "verknüpfte Personen")),
      d.events.length ? h("section", { class: "card wide" },
        h("div", { class: "head" }, h("div", {}, h("h2", {}, "Die Fotos"),
          h("p", { class: "sub" }, "Neueste zuerst. Ein Klick öffnet das Original.")),
        h("select", { "aria-label": "Anlass", onchange: e => show(e.target.value) }, h("option", { value: "" }, "Alle Anlässe"),
          d.kinds.map(k => h("option", { value: k.label }, `${k.label} (${number.format(k.value)})`)))), holder)
        : card("Keine Treffer", "In dieser Auswahl gibt es kein Foto, das an einem besonderen Tag entstand und die Person selbst zeigt.",
          h("p", { class: "sub" }, "Gezählt werden nur bestätigte Gesichter und taggenaue Daten im Stammbaum."), { wide: true }),
      barCard("Nach Anlass", "Taufe, Konfirmation, eigene Ereignistypen: alles, was in Gramps ein genaues Datum hat", d.kinds, { name: "Anlass" }),
      columnCard("Pro Jahr", null, d.years, { go: yearLink }),
      card("Wessen Geburtstage sind festgehalten?", "Erlebte Geburtstage, von denen es ein Foto der Person gibt", d.birthdays.length ? table(d.birthdays, [
        { key: "name", label: "Person", cell: r => h("a", { href: personLink(r) }, r.name) },
        { key: "with", label: "Mit Foto", numeric: true }, { key: "of", label: "Geburtstage", numeric: true },
        { key: "share", label: "Anteil", numeric: true, format: percent }, { key: "photos", label: "Fotos", numeric: true },
        { key: "last", label: "Zuletzt", format: day }], { sortable: true }) : NOTHING(), { wide: true }));
  },

  time(d) {
    const period = x => x ? `${day(x.from)} bis ${day(x.to)}` : null;
    return grid(
      tiles(tile("Längste Serie", d.streak ? plural(d.streak.days, "Tag", "Tage") : "–", period(d.streak)),
        tile("Längste Pause", d.gap ? plural(d.gap.days, "Tag", "Tage") : "–", period(d.gap)),
        tile("Üblicher Fototag", `${decimal(d.median_day)} Aufnahmen`, "Median der Tage mit Aufnahmen"),
        tile("Ohne Datum", number.format(d.undated))),
      heatCard("Kalender", "Aufnahmen je Monat", { ...d.months, rows: d.months.rows.map(month) }, { wide: true, name: "Monat" }),
      heatCard("Wochentag und Uhrzeit", null, d.clock, { wide: true, name: "Tag", columnTitle: c => `${c} Uhr`, rowTitle: r => DAYS[r] }),
      columnCard("Im Jahreslauf", "Alle Jahre zusammen", seasonRows(d.season), { name: "Monat" }),
      card("Wachstum der Sammlung", "Aufnahmen bis zum Jahresende", d.cumulative.length ? area(d.cumulative, { label: "Wachstum der Sammlung", unit: "Aufnahmen" }) : NOTHING(),
        { data: [d.cumulative, [{ key: "label", label: "Jahr" }, { key: "value", label: "Aufnahmen", numeric: true }]] }),
      card("Tage mit den meisten Aufnahmen", null, table(d.top_days, [{ key: "label", label: "Tag", format: day },
        { key: "value", label: "Aufnahmen", numeric: true }, { key: "persons", label: "Mit", format: p => p.join(", ") || "–" }]), { wide: true }));
  },

  places(d) {
    if (!d.located) return grid(card("Keine Positionen", "In dieser Auswahl hat keine Aufnahme GPS-Koordinaten.", NOTHING(), { wide: true }));
    const degrees = v => v.toFixed(3).replace(".", ",");
    return grid(
      tiles(tile("Länder", number.format(d.country_count), null, true), tile("Orte", number.format(d.places), "auf etwa 10 km gerundet"),
        tile("Mit GPS-Position", percent(d.located / d.total), `${number.format(d.located)} von ${number.format(d.total)}`)),
      card("Karte", "Punktfläche nach Anzahl der Aufnahmen", map(d.cells, { label: "Karte der Aufnahmeorte" }), { wide: true, data: [d.cells.slice(0, 200), [
        { key: "lat", label: "Breite", numeric: true, format: v => decimal(v) }, { key: "lon", label: "Länge", numeric: true, format: v => decimal(v) }, { key: "value", label: "Aufnahmen", numeric: true }]] }),
      barCard("Aufnahmen je Land", null, d.countries.slice(0, 25), { name: "Land", columns: [{ key: "first", label: "Erstes Foto", format: day }] }),
      stack(
        columnCard("Länder pro Jahr", null, d.per_year, { unit: "Länder", wide: true }),
        card("Äußerste Punkte", null, table(Object.entries(d.extremes).map(([label, p]) => ({ label, ...p })), [
          { key: "label", label: "Foto" }, { key: "country", label: "Land" }, { key: "date", label: "Datum", format: day },
          { key: "path", label: "Datei", path: true, cell: r => [r.path, h("div", { class: "sub" }, `${degrees(r.lat)}, ${degrees(r.lon)}`)] }]), { wide: true })));
  },

  camera(d) {
    return grid(
      tiles(tile("Kameramodelle", number.format(d.model_count), d.without ? `${number.format(d.without)} Aufnahmen ohne Angabe` : null, true),
        tile("Übliche Auflösung", d.megapixels_median ? `${decimal(d.megapixels_median)} MP` : "–", "Median aller Fotos"),
        ...d.shapes.map(x => tile({ Quer: "Querformat", Hoch: "Hochformat", Quadratisch: "Quadratisch" }[x.label], number.format(x.value)))),
      barCard("Kameras", null, d.models, { name: "Kamera" }), barCard("Objektive", null, d.lenses, { name: "Objektiv" }),
      heatCard("Kameras im Lauf der Jahre", null, d.usage, { wide: true, name: "Kamera" }),
      columnCard("Brennweite", "In mm, umgerechnet auf Kleinbild", d.focal, { name: "Brennweite" }), columnCard("Blende", "Blendenzahl", d.aperture, { name: "Blende" }),
      columnCard("Empfindlichkeit", "ISO", d.iso, { name: "ISO" }), columnCard("Belichtungszeit", "In Sekunden", d.exposure, { name: "Zeit" }),
      columnCard("Auflösung", "In Megapixeln", d.megapixels, { name: "Megapixel" }),
      barCard("Dateiformate", null, d.formats.map(r => ({ ...r, extra: [{ value: size(r.bytes), label: "Speicherplatz" }] })),
        { name: "Format", columns: [{ key: "bytes", label: "Speicherplatz", numeric: true, format: size }] }));
  },

  organize(d) {
    const names = rows => rows.map(r => ({ ...r, label: LABELS[r.label] ?? r.label }));
    return grid(
      tiles(tile("Stichwörter", number.format(d.tag_count), `${decimal(d.tags_per_photo)} je Aufnahme`), tile("Unbenutzte Stichwörter", number.format(d.unused_tags), "in der ganzen Sammlung"),
        tile("Alben", number.format(d.album_count)), tile("Gruppierte Aufnahmen", number.format(d.grouped), "hinter einem anderen Bild")),
      barCard("Stichwörter", "Ohne Personen", d.tags, { name: "Stichwort" }), barCard("Größte Alben", null, d.albums, { name: "Album" }),
      columnCard("Bewertungen", null, d.ratings, { name: "Sterne" }), barCard("Speicherplatz je Album", null, d.volume, { name: "Album", unit: "Speicherplatz", format: size }),
      barCard("Farbmarkierungen", null, names(d.colors), { name: "Farbe" }), barCard("Auswahlmarkierungen", null, names(d.picks), { name: "Markierung" }));
  },
};

// --- Gramps verknüpfen ---

function describe(p) {
  return [h("strong", {}, p.name), ` ${p.life}`, h("div", { class: "sub" },
    [p.parents && `Eltern: ${p.parents}`, p.partners && `Partner: ${p.partners}`, p.id].filter(Boolean).join(" · "))];
}

function personSearch(label, choose, onclose) {
  const list = h("ul", { class: "results" });
  let turn = 0;
  const input = h("input", { type: "search", placeholder: "Name oder Gramps-ID", "aria-label": label, oninput: async () => {
    const mine = ++turn;
    const text = input.value.trim();
    if (!text) return list.replaceChildren();
    const { rows } = await api(`search?q=${encodeURIComponent(text)}`).catch(e => ({ rows: [], e }));
    if (mine !== turn) return;
    list.replaceChildren(...rows.length ? rows.map(p => h("li", {}, h("button", { type: "button", onclick: () => choose(p) }, "Wählen"), h("div", {}, describe(p))))
      : [h("li", { class: "sub" }, "Niemand gefunden.")]);
  } });
  return { input, node: h("div", {}, h("div", { class: "actions" }, input, onclose && h("button", { type: "button", class: "plain", onclick: onclose }, "Abbrechen")), list) };
}

let linkFilter = "open";

function linksPage(d) {
  const message = h("p", { class: "message", role: "status" });
  const say = (text, bad) => { message.textContent = text; message.className = `message ${bad ? "bad" : "ok"}`; };
  /** Führt eine Änderung aus und lädt die Seite neu; die Meldung bleibt stehen. */
  const act = async (button, path, body, done) => {
    if (button) button.disabled = true;
    try {
      const result = await api(path, body);
      notice = typeof done === "function" ? done(result) : done;
      await start();
    } catch (error) { say(error.message, true); if (button) button.disabled = false; }
  };
  if (notice) { say(notice); notice = null; }

  const path = (key, label, hint, value) => {
    const input = h("input", { id: `path-${key}`, value: value ?? "", placeholder: hint, spellcheck: "false" });
    return h("form", { class: "field", onsubmit: e => { e.preventDefault(); act(e.submitter, "settings", { [key]: input.value }, "Gespeichert und geladen."); } },
      h("label", { for: `path-${key}` }, label), h("div", { class: "actions" }, input, h("button", {}, "Laden")));
  };
  const treeName = h("input", { id: "tree", list: "trees", value: state.gramps_tree ?? "", placeholder: "Name des Stammbaums" });
  const direct = state.trees.length || state.gramps_tree ? h("form", { class: "field", onsubmit: e => {
    e.preventDefault();
    say("Gramps exportiert den Stammbaum …");
    act(e.submitter, "gramps-export", { tree: treeName.value }, "Stammbaum aus Gramps übernommen.");
  } }, h("label", { for: "tree" }, "Oder direkt aus Gramps holen (Gramps muss dafür geschlossen sein)"),
    h("div", { class: "actions" }, treeName, h("datalist", { id: "trees" }, state.trees.map(t => h("option", { value: t }))), h("button", {}, state.gramps_tree ? "Aktualisieren" : "Holen"))) : null;

  const setup = card("Datenquellen", "Beide werden nur gelesen. Verknüpfungen speichert die App getrennt davon.", h("div", {},
    path("digikam", "digiKam-Datenbank (digikam4.db)", "/pfad/zu/digikam4.db", state.digikam?.path ?? state.settings.digikam),
    path("gramps", "Gramps-Stammbaum (.gramps oder .gpkg)", "/pfad/zu/stammbaum.gramps", state.settings.gramps), direct, message));

  const search = state.gramps && personSearch("Ausgangsperson suchen", p => act(null, "home", { handle: p.handle }, `${p.name} ist jetzt die Ausgangsperson.`));
  const home = state.gramps ? card("Ausgangsperson", "Verwandtschaftsgrade werden aus Sicht dieser Person benannt, meist du selbst.",
    h("div", {}, h("p", {}, h("strong", {}, state.gramps.home?.name ?? "Noch nicht festgelegt")), h("div", { style: { marginTop: "10px" } }, search.node)))
    : card("So kommt der Stammbaum hierher", null, h("ol", {}, h("li", {}, "In Gramps „Stammbäume → Exportieren“ wählen."),
      h("li", {}, "Als Format „Gramps XML“ nehmen und die Datei speichern."), h("li", {}, "Links den Pfad zu dieser Datei eintragen.")));
  if (!d.connected) return grid(setup, home);

  const counts = { open: 0, linked: 0, none: 0 };
  const group = r => r.status === "orphan" ? "open" : r.status;
  d.rows.forEach(r => counts[group(r)]++);
  const certain = d.rows.filter(r => r.certain).length;
  const body = h("div");
  const set = (row, status, p) => act(null, "link", { person: row.person, status, handle: p?.handle },
    status === "linked" ? `${row.name} ist mit ${p.name} verknüpft.` : status === "none" ? `${row.name} ist als „nicht im Stammbaum“ vermerkt.` : `Verknüpfung von ${row.name} ist gelöst.`);

  const line = row => {
    const target = h("td"), buttons = h("td", {}, h("div", { class: "actions" }));
    const put = (...nodes) => buttons.firstChild.replaceChildren(...nodes);
    const button = (text, action, kind) => h("button", { type: "button", class: kind, onclick: action, "aria-label": `${text}: ${row.name}` }, text);
    const reset = () => {
      if (row.status === "linked") {
        target.replaceChildren(...describe(row.linked));
        put(button("Lösen", () => set(row, "open")));
        return;
      }
      if (row.status === "none") {
        target.replaceChildren("Nicht im Stammbaum");
        put(button("Zurücksetzen", () => set(row, "open")));
        return;
      }
      let chosen = row.suggestions[0];
      const detail = h("div");
      const show = () => detail.replaceChildren(...describe(chosen), h("div", { class: "sub" },
        [chosen.similarity >= .88 ? "Name passt" : chosen.similarity >= .6 ? "Name passt teilweise" : "Unsicher", chosen.reason, chosen.taken && "bereits verknüpft"].filter(Boolean).join(" · ")));
      const orphan = row.status === "orphan" && h("div", { class: "sub" }, "Die frühere Verknüpfung gibt es in diesem Stammbaum nicht mehr.");
      if (chosen) {
        show();
        target.replaceChildren(...[orphan, row.suggestions.length > 1 && h("select", { "aria-label": `Vorschläge für ${row.name}`, onchange: e => { chosen = row.suggestions[e.target.value]; show(); } },
          row.suggestions.map((p, i) => h("option", { value: i }, `${p.name} ${p.life}`))), detail].filter(Boolean));
      } else target.replaceChildren(...[orphan, h("span", { class: "sub" }, "Kein Vorschlag")].filter(Boolean));
      put(...[chosen && button("Verknüpfen", () => set(row, "linked", chosen)),
        button("Suchen", () => {
          const s = personSearch(`Person für ${row.name} suchen`, p => set(row, "linked", p), reset);
          target.replaceChildren(s.node); put(); s.input.focus();
        }), button("Nicht im Stammbaum", () => set(row, "none"), "plain")].filter(Boolean));
    };
    reset();
    return h("tr", {}, h("td", {}, h("a", { href: personLink(row) }, row.name)), h("td", { class: "n" }, number.format(row.photos)), target, buttons);
  };
  const fill = () => {
    const rows = d.rows.filter(r => linkFilter === "all" || group(r) === linkFilter);
    body.replaceChildren(rows.length ? h("div", { class: "scroll tall links" }, h("table", {}, h("thead", {}, h("tr", {},
      ["digiKam-Person", "Fotos", "Person im Stammbaum", ""].map((t, i) => h("th", { scope: "col", class: i === 1 ? "n" : null }, t)))), h("tbody", {}, rows.map(line))))
      : h("p", { class: "empty" }, linkFilter === "open" ? "Alles zugeordnet." : "Hier ist nichts."));
  };
  fill();
  const pick = h("select", { "aria-label": "Anzeigen", onchange: e => { linkFilter = e.target.value; fill(); } },
    [["open", `Offen (${counts.open})`], ["linked", `Verknüpft (${counts.linked})`], ["none", `Nicht im Stammbaum (${counts.none})`], ["all", `Alle (${d.rows.length})`]]
      .map(([v, t]) => h("option", { value: v, selected: v === linkFilter }, t)));
  return grid(setup, home, h("section", { class: "card wide" },
    h("div", { class: "head" }, h("div", {}, h("h2", {}, "Personen zuordnen"),
      h("p", { class: "sub" }, "Vorschläge entstehen aus Namen, auch Ehe- und Rufnamen, und dem Abgleich der Fotodaten mit der Lebenszeit.")),
    h("div", { class: "actions" }, pick, certain ? h("button", { type: "button", class: "primary", onclick: e =>
      act(e.target, "link-certain", {}, r => `${plural(r.linked, "Person", "Personen")} verknüpft.`) }, `${certain} eindeutige übernehmen`) : null)), body));
}
let notice = null;

// --- Rahmen ---

function drawFilters() {
  const box = document.getElementById("filters"), { page, id, query } = route(), info = state.digikam;
  box.hidden = !info || page === "links";
  if (box.hidden) return;
  const apply = change => { location.hash = to(page + (id ? `/${id}` : ""), change).slice(1); };
  const select = (key, label, options) => h("label", {}, label, h("select", { "aria-label": label, onchange: e => apply({ [key]: e.target.value }) },
    options.map(([v, t]) => h("option", { value: v, selected: String(v) === (query.get(key) ?? "") }, t))));
  const years = [];
  if (info.years) for (let y = info.years[1]; y >= info.years[0]; y--) years.push([y, y]);
  box.replaceChildren(...[
    select("from", "Von", [["", "Anfang"], ...years]), select("to", "bis", [["", "heute"], ...years]),
    select("kind", "Art", [["", "alle"], ["photo", "Fotos"], ["video", "Videos"], ["audio", "Audio"]]),
    page !== "person" && select("person", "Mit Person", [["", "egal"], ...info.persons.map(p => [p.id, p.name])]),
    info.roots.length > 1 && select("root", "Sammlung", [["", "alle"], ...info.roots.map(r => [r.id, r.label])]),
    info.grouped && select("grouped", "Gruppen", [["", "alle Aufnahmen"], ["skip", "nur das obere Bild"]]),
    query.size > 0 && h("button", { type: "button", class: "plain", onclick: () => { location.hash = `/${page}${id ? `/${id}` : ""}`; } }, "Filter zurücksetzen")].filter(Boolean));
}

async function render() {
  const mine = ++view, { page, id, query } = route();
  hideTip();
  document.getElementById("tabs").replaceChildren(...TABS.map(([key, label]) =>
    h("a", { href: to(key), "aria-current": key === page || (page === "person" && key === "people") ? "page" : null }, label)));
  drawFilters();
  main.classList.add("busy");
  let content;
  try {
    if (page === "links" || !state.digikam) {
      content = linksPage(state.digikam ? await api("links") : { connected: false });
    } else if (page === "person") {
      content = pages.person(await api(`person/${encodeURIComponent(id)}?${query}`));
    } else if (pages[page]) {
      content = pages[page](await api(`section/${page}?${query}`));
    } else { location.hash = "/overview"; return; }
  } catch (error) {
    console.error(error);
    content = grid(card("Das hat nicht geklappt", null, h("p", {}, error.message), { wide: true }));
  }
  if (mine !== view) return;
  const errors = Object.entries(state.errors).map(([key, text]) => h("section", { class: "card wide notice" },
    h("h2", {}, key === "gramps" ? "Stammbaum nicht geladen" : "digiKam-Datenbank nicht geladen"), h("p", {}, text)));
  if (errors.length) content.prepend(...errors);
  main.replaceChildren(content);
  main.classList.remove("busy");
}

async function start() {
  try { state = await api("state"); } catch (error) {
    main.replaceChildren(grid(card("Keine Verbindung", null, h("p", {}, `${error.message}. Läuft das Programm noch?`), { wide: true })));
    return;
  }
  document.getElementById("source").textContent = [state.digikam?.path, state.gramps && `Stammbaum: ${plural(state.gramps.persons, "Person", "Personen")}`].filter(Boolean).join(" · ");
  await render();
}

document.getElementById("reload").addEventListener("click", async e => {
  e.target.disabled = true;
  await api("reload", {}).catch(error => console.error(error));
  await start();
  e.target.disabled = false;
});
addEventListener("hashchange", () => { scrollTo(0, 0); render(); });
start();
