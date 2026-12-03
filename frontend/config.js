// Optional: paste a Google Apps Script web-app URL to collect the "رأيك يهمنا" feedback.
// Same Apps Script as the masari-check site, so both write to the same Google Sheet.
// Empty = feedback is kept only in this browser (localStorage), nothing is sent anywhere.
// RATINGS_URL: web-app URL of docs/apps-script/Ratings.gs, for the 👍/👎 ratings and their reasons
// (written to a "Ratings" tab). Empty = ratings go only to the server log.
const MASARI_CONFIG = { FEEDBACK_URL: "https://script.google.com/macros/s/AKfycbxW4h1H0Ergmib-Y2Ry6TLOGVf0feWEG2XbMPVHN4I0gVycGanmeoQSBiuly6n_XzydZw/exec", RATINGS_URL: "https://script.google.com/macros/s/AKfycbxB0gzv6lOAp3ZTLgChn212YryUlwl1zYyu3j9ebj7tjtzJmrAyC_vfin-wGBZxFWmtwQ/exec" };
