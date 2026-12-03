// Every word of the Google audit report and teaser, FR and EN.
// Tone: positive, specific, never condescending. No scores, no grades, no absolute "only Google" claims.
// Website findings always end with what they cost on Google.

export type Lang = "fr" | "en";
export type Copy = { fr: string; en: string };

export const SECTION: Record<"maps" | "profile" | "reviews" | "ads" | "website" | "next", Copy> = {
  maps: { fr: "Votre position dans Google Maps", en: "Your position in Google Maps" },
  profile: { fr: "Votre fiche Google", en: "Your Google profile" },
  reviews: { fr: "Vos avis", en: "Your reviews" },
  ads: { fr: "Publicité", en: "Ads" },
  website: { fr: "Comment votre site influence vos résultats Google", en: "How your website affects your Google results" },
  next: { fr: "Prochaines étapes", en: "Next steps" },
};

export const BADGE: Record<"gap" | "ok" | "unknown", Copy> = {
  gap: { fr: "À améliorer", en: "To improve" },
  ok: { fr: "En place", en: "In place" },
  unknown: { fr: "Non vérifié", en: "Not checked" },
};

export const UI: Record<string, Copy> = {
  title: { fr: "Votre audit Google", en: "Your Google audit" },
  intro: {
    fr: "Voici comment {clinic} se présente quand un patient cherche « {query} » près de chez vous, comparé aux cliniques autour.",
    en: "Here is how {clinic} shows up when a patient searches “{query}” near you, compared with the clinics around you.",
  },
  competitorsTitle: { fr: "Les cliniques devant vous", en: "The clinics ahead of you" },
  competitorsTop: { fr: "Les 3 premières cliniques", en: "The top 3 clinics" },
  colClinic: { fr: "Clinique", en: "Clinic" },
  colRating: { fr: "Note", en: "Rating" },
  colReviews: { fr: "Avis", en: "Reviews" },
  cta: { fr: "Réserver un appel de 30 minutes", en: "Book a 30-minute call" },
  ctaLead: {
    fr: "On regarde ces points ensemble, avec vos chiffres, en 30 minutes. Gratuit, sans engagement.",
    en: "We'll go through these points together, with your numbers, in 30 minutes. Free, no commitment.",
  },
  nextNone: {
    fr: "Votre présence Google est solide sur les points vérifiés. Un appel de 30 minutes peut confirmer où gagner encore du terrain.",
    en: "Your Google presence is solid on the points we checked. A 30-minute call can confirm where there's still ground to gain.",
  },
  signoff: { fr: "Hamza — SSS Marketing", en: "Hamza — SSS Marketing" },
  footer: {
    fr: "Vous recevez ce rapport parce que vous l'avez demandé sur sss.marketing/audit. SSS Marketing, 3-405 rue Prince-Arthur Ouest, Montréal (Québec) H2X 1T3. Répondez « stop » pour ne plus recevoir de courriels.",
    en: "You're receiving this report because you requested it at sss.marketing/audit. SSS Marketing, 3-405 Prince-Arthur St. West, Montréal (Québec) H2X 1T3. Reply “stop” to receive no further emails.",
  },
  subject: { fr: "Votre audit Google — {clinic}", en: "Your Google audit — {clinic}" },
};

// Finding copy, keyed by Finding.key.
export const FINDING: Record<string, Copy> = {
  "maps.top3": {
    fr: "Vous êtes {ordinal} dans Google Maps pour « {query} ». Les trois premières places reçoivent la majorité des appels : vous y êtes.",
    en: "You're #{position} in Google Maps for “{query}”. The top three spots get most of the calls, and you're in them.",
  },
  "maps.below": {
    fr: "Vous êtes {ordinal} dans Google Maps pour « {query} ». Les patients appellent surtout les trois premières cliniques affichées.",
    en: "You're #{position} in Google Maps for “{query}”. Patients mostly call the first three clinics shown.",
  },
  "maps.notfound": {
    fr: "Votre clinique n'apparaît pas dans les 20 premiers résultats Google Maps pour « {query} » autour de votre adresse.",
    en: "Your clinic doesn't appear in the first 20 Google Maps results for “{query}” around your address.",
  },
  "maps.unavailable": {
    fr: "Le classement Google Maps n'a pas pu être mesuré cette fois-ci. On le vérifie avec vous lors de l'appel.",
    en: "We couldn't measure your Google Maps ranking this time. We'll check it with you on the call.",
  },
  "profile.hours.ok": { fr: "Vos heures d'ouverture sont affichées.", en: "Your opening hours are listed." },
  "profile.hours.gap": {
    fr: "Vos heures d'ouverture ne sont pas affichées. Google met de l'avant les fiches complètes, et les patients veulent savoir si vous êtes ouverts.",
    en: "Your opening hours aren't listed. Google favours complete profiles, and patients want to know if you're open.",
  },
  "profile.photos.ok": { fr: "Votre fiche a des photos.", en: "Your profile has photos." },
  "profile.photos.gap": {
    fr: "Votre fiche compte peu de photos ({photos}). Des photos récentes de la clinique et de l'équipe rendent la fiche plus complète et rassurent les nouveaux patients.",
    en: "Your profile has few photos ({photos}). Recent photos of the clinic and team make the profile more complete and reassure new patients.",
  },
  "profile.hours.unknown": { fr: "Heures d'ouverture : non vérifiées.", en: "Opening hours: not checked." },
  "profile.photos.unknown": { fr: "Photos de la fiche : non vérifiées.", en: "Profile photos: not checked." },
  "profile.website.unknown": { fr: "Lien vers le site : non vérifié.", en: "Website link: not checked." },
  "profile.website.ok": { fr: "Votre site web est relié à votre fiche.", en: "Your website is linked to your profile." },
  "profile.website.gap": {
    fr: "Aucun site web n'est relié à votre fiche Google. C'est un des signaux que Google utilise pour classer les cliniques.",
    en: "No website is linked to your Google profile. It's one of the signals Google uses to rank clinics.",
  },
  "reviews.count.ok": {
    fr: "{count} avis, note de {rating}. C'est au niveau des cliniques autour de vous (médiane : {median}).",
    en: "{count} reviews, rated {rating}. That's in line with the clinics around you (median: {median}).",
  },
  "reviews.count.gap": {
    fr: "{count} avis, note de {rating}. Les cliniques devant vous en ont {median} en médiane. Le nombre d'avis pèse dans le classement Maps.",
    en: "{count} reviews, rated {rating}. The clinics ahead of you have a median of {median}. Review count weighs on the Maps ranking.",
  },
  "reviews.count.unknown": {
    fr: "{count} avis, note de {rating}.",
    en: "{count} reviews, rated {rating}.",
  },
  "reviews.recent.ok": {
    fr: "Votre dernier avis date de {days} jours. Des avis réguliers montrent à Google que la clinique est active.",
    en: "Your latest review is {days} days old. Regular reviews show Google the clinic is active.",
  },
  "reviews.recent.gap": {
    fr: "Votre dernier avis date de {days} jours. Google tient compte de la fréquence des nouveaux avis.",
    en: "Your latest review is {days} days old. Google takes the pace of new reviews into account.",
  },
  "reviews.count.none": {
    fr: "Votre fiche n'a encore aucun avis Google. Le nombre d'avis pèse dans le classement Maps, et les patients comparent les avis avant d'appeler.",
    en: "Your profile has no Google reviews yet. Review count weighs on the Maps ranking, and patients compare reviews before calling.",
  },
  "reviews.recent.old": {
    fr: "Parmi les avis que Google met en avant sur votre fiche, le plus récent date de {days} jours. Google tient compte de la fréquence des nouveaux avis : on vérifie le rythme réel avec vous lors de l'appel.",
    en: "Among the reviews Google highlights on your profile, the newest is {days} days old. Google takes the pace of new reviews into account; we'll check the actual pace with you on the call.",
  },
  "reviews.recent.unknown": {
    fr: "Nous n'avons pas trouvé de date pour vos avis récents.",
    en: "We couldn't find a date for your recent reviews.",
  },
  "ads.unchecked": {
    fr: "Les annonces sur le nom de votre clinique ne sont pas incluses dans cet audit. On peut les regarder ensemble lors de l'appel.",
    en: "Ads on your clinic's name aren't part of this audit. We can look at them together on the call.",
  },
  "website.speed.gap": {
    fr: "Votre site met {s} s à s'afficher sur mobile. Google en tient compte dans le classement, et une partie des patients repart avant de voir votre numéro.",
    en: "Your site takes {s} s to load on mobile. Google factors that into rankings, and some patients leave before they see your number.",
  },
  "website.speed.mid": {
    fr: "Votre site met {s} s à s'afficher sur mobile. Sous 2,5 s, Google le considère comme rapide.",
    en: "Your site takes {s} s to load on mobile. Under 2.5 s, Google considers it fast.",
  },
  "website.speed.ok": {
    fr: "Votre site s'affiche en {s} s sur mobile. Google le considère comme rapide.",
    en: "Your site loads in {s} s on mobile. Google considers it fast.",
  },
  "website.speed.unknown": {
    fr: "Vitesse mobile : non vérifiée cette fois-ci.",
    en: "Mobile speed: not checked this time.",
  },
  "website.booking.ok": {
    fr: "Les patients peuvent réserver en ligne depuis votre site.",
    en: "Patients can book online from your site.",
  },
  "website.booking.gap": {
    fr: "Nous n'avons pas trouvé de réservation en ligne sur votre page d'accueil. Les patients qui arrivent de Google le soir ou la fin de semaine ne peuvent qu'appeler.",
    en: "We didn't find online booking on your homepage. Patients arriving from Google in the evening or on weekends can only call.",
  },
  "website.booking.unknown": { fr: "Réservation en ligne : non vérifiée.", en: "Online booking: not checked." },
  "website.cdcp.ok": {
    fr: "Votre site parle du RCSD. Les patients qui cherchent « dentiste RCSD » sur Google trouvent une réponse chez vous.",
    en: "Your site covers the CDCP. Patients searching “CDCP dentist” on Google find an answer with you.",
  },
  "website.cdcp.gap": {
    fr: "Nous n'avons pas trouvé de page RCSD depuis votre page d'accueil. Des patients cherchent « dentiste RCSD » sur Google, et une page claire sur le RCSD aide votre site à ressortir pour cette recherche.",
    en: "We didn't find a CDCP page from your homepage. Patients search “CDCP dentist” on Google, and a clear CDCP page helps your site show up for that search.",
  },
  "website.cdcp.unknown": { fr: "Page RCSD : non vérifiée.", en: "CDCP page: not checked." },
  "website.nap.ok": {
    fr: "Le numéro sur votre site est le même que sur Google.",
    en: "The phone number on your site matches Google.",
  },
  "website.nap.gap": {
    fr: "Le numéro sur votre site n'est pas le même que sur votre fiche Google. Des coordonnées qui ne concordent pas peuvent nuire à votre position dans Maps.",
    en: "The phone number on your site differs from your Google profile. Details that don't match can hurt your Maps position.",
  },
  "website.nap.unknown": { fr: "Concordance du numéro : non vérifiée.", en: "Phone number match: not checked." },
};

// Short action line per gap, used in "Next steps".
export const NEXT: Record<string, Copy> = {
  "maps.below": { fr: "Monter dans les 3 premières places de Google Maps.", en: "Move into the top 3 in Google Maps." },
  "maps.notfound": { fr: "Faire apparaître la clinique dans Google Maps autour de votre adresse.", en: "Get the clinic showing in Google Maps around your address." },
  "profile.hours.gap": { fr: "Ajouter vos heures d'ouverture à votre fiche.", en: "Add your opening hours to your profile." },
  "profile.photos.gap": { fr: "Ajouter des photos récentes à votre fiche.", en: "Add recent photos to your profile." },
  "profile.website.gap": { fr: "Relier votre site web à votre fiche Google.", en: "Link your website to your Google profile." },
  "reviews.count.gap": { fr: "Augmenter le nombre d'avis Google.", en: "Grow your number of Google reviews." },
  "reviews.count.none": { fr: "Obtenir vos premiers avis Google.", en: "Get your first Google reviews." },
  "website.speed.gap": { fr: "Accélérer votre site sur mobile.", en: "Speed up your site on mobile." },
  "website.booking.gap": { fr: "Ajouter la réservation en ligne à votre site.", en: "Add online booking to your site." },
  "website.cdcp.gap": { fr: "Ajouter une page RCSD à votre site.", en: "Add a CDCP page to your site." },
  "website.nap.gap": { fr: "Uniformiser votre numéro entre le site et Google.", en: "Make your phone number match between your site and Google." },
};

export const TEASER: Record<string, Copy> = {
  "teaser.rating": { fr: "Note Google : {rating} ★ ({count} avis)", en: "Google rating: {rating} ★ ({count} reviews)" },
  "teaser.rating.none": { fr: "Note Google : aucun avis pour l'instant", en: "Google rating: no reviews yet" },
  "teaser.recent": { fr: "Dernier avis : il y a {days} jours", en: "Latest review: {days} days ago" },
  "teaser.recent.old": { fr: "Dernier avis mis en avant par Google : il y a {days} jours", en: "Latest review Google highlights: {days} days ago" },
  "teaser.recent.unknown": { fr: "Dernier avis : date inconnue", en: "Latest review: date unknown" },
  "teaser.booking.ok": { fr: "Réservation en ligne : trouvée", en: "Online booking: found" },
  "teaser.booking.gap": { fr: "Réservation en ligne : non trouvée sur la page d'accueil", en: "Online booking: not found on the homepage" },
  "teaser.booking.unknown": { fr: "Réservation en ligne : site non vérifié", en: "Online booking: site not checked" },
  "teaser.cdcp.ok": { fr: "Page RCSD : trouvée", en: "CDCP page: found" },
  "teaser.cdcp.gap": { fr: "Page RCSD : non trouvée", en: "CDCP page: not found" },
  "teaser.cdcp.unknown": { fr: "Page RCSD : site non vérifié", en: "CDCP page: site not checked" },
  "teaser.speed.gap": { fr: "Vitesse mobile : {s} s, lent pour Google", en: "Mobile speed: {s} s, slow for Google" },
  "teaser.speed.mid": { fr: "Vitesse mobile : {s} s", en: "Mobile speed: {s} s" },
  "teaser.speed.ok": { fr: "Vitesse mobile : {s} s, rapide", en: "Mobile speed: {s} s, fast" },
  "teaser.speed.unknown": { fr: "Vitesse mobile : non mesurée", en: "Mobile speed: not measured" },
};

export function fill(t: string, values: Record<string, string | number>): string {
  return t.replace(/\{(\w+)\}/g, (_, k) => (k in values ? String(values[k]) : `{${k}}`));
}
