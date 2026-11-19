/*
 * Consentement aux cookies (Google Ads + mode Consentement v2).
 * Par défaut, aucun cookie publicitaire n'est déposé (consentement « denied », défini dans le <head> de chaque page).
 * Le choix du visiteur est mémorisé 6 mois dans le navigateur (localStorage « lc-consent »).
 * Un lien « Cookies » (classe .lc-consent-open) dans le pied de page rouvre le bandeau.
 */
(function () {
    var KEY = 'lc-consent';
    var DUREE = 182 * 24 * 3600 * 1000; // 6 mois

    function lire() {
        try {
            var c = JSON.parse(localStorage.getItem(KEY));
            if (c && (c.v === 'granted' || c.v === 'denied') && Date.now() - c.t < DUREE) return c.v;
        } catch (e) {}
        return null;
    }

    function enregistrer(v) {
        try { localStorage.setItem(KEY, JSON.stringify({ v: v, t: Date.now() })); } catch (e) {}
    }

    function supprimerCookiesGoogleAds() {
        var noms = document.cookie.split(';').map(function (c) { return c.split('=')[0].trim(); });
        var host = location.hostname;
        var domaines = ['', host, '.' + host, '.' + host.split('.').slice(-2).join('.')];
        noms.forEach(function (n) {
            if (n.indexOf('_gcl') !== 0) return;
            domaines.forEach(function (d) {
                document.cookie = n + '=; Max-Age=0; path=/' + (d ? '; domain=' + d : '');
            });
        });
    }

    function appliquer(v) {
        if (typeof gtag !== 'function') return;
        gtag('consent', 'update', {
            ad_storage: v,
            ad_user_data: v,
            ad_personalization: v
        });
    }

    function fermer() {
        var b = document.getElementById('lc-consent');
        if (b) b.parentNode.removeChild(b);
    }

    function choisir(v) {
        enregistrer(v);
        appliquer(v);
        if (v === 'denied') supprimerCookiesGoogleAds();
        fermer();
    }

    function ouvrir() {
        if (document.getElementById('lc-consent')) return;
        var b = document.createElement('div');
        b.id = 'lc-consent';
        b.className = 'lc-consent';
        b.setAttribute('role', 'dialog');
        b.setAttribute('aria-label', 'Gestion des cookies');
        b.innerHTML =
            '<p><strong>Cookies</strong> : avec votre accord, j\'utilise des cookies Google Ads pour mesurer l\'efficacité de mes annonces. ' +
            'Vous pouvez les accepter ou les refuser, le site fonctionne de la même façon. ' +
            '<a href="/mentions-legales#cookies">En savoir plus</a></p>' +
            '<div class="lc-consent-actions">' +
            '<button type="button" class="lc-consent-btn lc-refuser">Refuser</button>' +
            '<button type="button" class="lc-consent-btn lc-accepter">Accepter</button>' +
            '</div>';
        document.body.appendChild(b);
        b.querySelector('.lc-refuser').addEventListener('click', function () { choisir('denied'); });
        b.querySelector('.lc-accepter').addEventListener('click', function () { choisir('granted'); });
    }

    function init() {
        if (lire() === null) ouvrir();
        var liens = document.querySelectorAll('.lc-consent-open');
        for (var i = 0; i < liens.length; i++) {
            liens[i].addEventListener('click', function (e) { e.preventDefault(); ouvrir(); });
        }
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
