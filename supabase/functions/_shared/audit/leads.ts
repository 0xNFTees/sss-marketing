// Creates or updates the CRM lead behind an audit request.
import type { AuditDb, LeadRow } from "./db.ts";
import type { Place } from "./places.ts";

export type LeadInput = {
  email: string; firstName: string; role: "owner" | "manager" | "other"; lang: "fr" | "en";
  updatesOptIn: boolean; clinic: Place; today: string; // YYYY-MM-DD
};

const ROLE_LABEL = { owner: "Owner", manager: "Manager", other: "Other" } as const;
const PROVS = "QC|ON|BC|AB|MB|SK|NS|NB|NL|PE|YT|NT|NU";

export function parseAddress(address: string): { city: string; prov: string } {
  const m = address.match(new RegExp(`(?:^|,)\\s*([^,]+?),\\s*(${PROVS})\\b`));
  return m ? { city: m[1].trim(), prov: m[2] } : { city: "", prov: "" };
}

export function domainOf(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    return new URL(url).hostname.replace(/^www\./, "").toLowerCase() || null;
  } catch {
    return null;
  }
}

// Hosts shared by many clinics: a website on one of these says nothing about which clinic it is.
const SHARED_HOSTS = [
  "facebook.com", "instagram.com", "linktr.ee", "sites.google.com", "business.site", "wixsite.com", "square.site",
  "dentalcorp.ca", "123dentist.com", "dentistry.ca", "gorendezvous.com", "janeapp.com", "dentitek.ca", "yelp.ca", "yelp.com",
];
const isShared = (d: string) => SHARED_HOSTS.some((h) => d === h || d.endsWith("." + h));

/** Exact-hostname match on the clinic's website, only when the lead isn't someone else's. */
async function findByClinicDomain(db: AuditDb, domain: string, email: string): Promise<LeadRow | null> {
  if (isShared(domain)) return null;
  const emailDomain = email.split("@")[1] || "";
  for (const l of await db.findLeadsByDomain(domain)) {
    if (domainOf(String(l.web || "")) !== domain) continue;
    const le = String(l.email || "").trim().toLowerCase();
    if (!le || le === email || le.split("@")[1] === domain || (emailDomain === domain && le.split("@")[1] === emailDomain)) return l;
  }
  return null;
}

export async function upsertAuditLead(db: AuditDb, i: LeadInput): Promise<string> {
  const email = i.email.trim().toLowerCase();
  const consent = i.updatesOptIn ? "express" : "inquiry";
  const proof = `Requested the free Google audit on sss.marketing/audit, ${i.today}` + (i.updatesOptIn ? " (ticked: SSS updates)" : "");
  const note = `${i.today}: requested the Google audit (${i.lang.toUpperCase()}) as ${ROLE_LABEL[i.role]}, ${email}.`;
  const domain = domainOf(i.clinic.website);
  const existing = (await db.findLeadByEmail(email)) || (domain ? await findByClinicDomain(db, domain, email) : null);
  const { city, prov } = parseAddress(i.clinic.address);

  if (existing) {
    const patch: Record<string, unknown> = {};
    const fillIfEmpty = (k: string, v: string) => { if (v && !String(existing[k] ?? "").trim()) patch[k] = v; };
    fillIfEmpty("email", email);
    fillIfEmpty("contact", i.firstName.trim());
    fillIfEmpty("clinic", i.clinic.name);
    fillIfEmpty("address", i.clinic.address);
    fillIfEmpty("city", city);
    fillIfEmpty("prov", prov);
    fillIfEmpty("phone", i.clinic.phone || "");
    fillIfEmpty("web", i.clinic.website || "");
    // Consent: an explicit opt-in upgrades; otherwise keep an existing basis, or record the inquiry.
    if (i.updatesOptIn && existing.consent !== "express") { patch.consent = "express"; patch.proof = proof; patch.proofDate = i.today; }
    else if (!String(existing.consent ?? "").trim()) { patch.consent = consent; patch.proof = proof; patch.proofDate = i.today; }
    patch.notes = [String(existing.notes ?? "").trim(), note].filter(Boolean).join("\n");
    await db.updateLead(existing.id, patch);
    return existing.id;
  }

  const id = await db.nextLeadId();
  const row: LeadRow = {
    id, clinic: i.clinic.name, contact: i.firstName.trim(), role: ROLE_LABEL[i.role], city, prov,
    address: i.clinic.address, phone: i.clinic.phone || "", email, web: i.clinic.website || "",
    lang: i.lang === "fr" ? "FR" : "EN", type: "clinic", stage: "new", owner: "",
    source: `Audit Google (sss.marketing/audit), ${i.today}`, consent, proof, proofDate: i.today,
    added: i.today, notes: note, dnc: false,
  };
  await db.insertLead(row);
  return id;
}
