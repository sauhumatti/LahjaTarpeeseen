import Link from 'next/link';

export default function TermsOfService() {
  return (
    <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
      <h1 className="text-4xl font-bold text-secondary-900 mb-8">
        Käyttöehdot
      </h1>

      <p className="text-gray-600 mb-8">
        Päivitetty: 6.1.2025
      </p>

      <div className="prose prose-lg max-w-none">
        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            1. Yleistä
          </h2>
          <p className="text-gray-700">
            Nämä käyttöehdot koskevat Lahjatarpeeseen-sivuston (lahjatarpeeseen.fi) käyttöä.
            Käyttämällä sivustoa hyväksyt nämä käyttöehdot ja sitoudut noudattamaan niitä.
            Mikäli et hyväksy näitä ehtoja, älä käytä sivustoa.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            2. Palvelun kuvaus
          </h2>
          <p className="text-gray-700 mb-4">
            Lahjatarpeeseen on lahjaideoiden suosittelusivusto, joka auttaa käyttäjiä löytämään
            sopivia lahjoja eri tilaisuuksiin. Palvelu sisältää:
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li><strong>Paju-lahja-apuri:</strong> Tekoälypohjainen chatbot, joka antaa personoituja lahjaehdotuksia</li>
            <li><strong>Lahjaideat-kategoriat:</strong> Kuratoidut tuotekokoelmat eri tilanteisiin</li>
            <li><strong>Tuotelinkit:</strong> Linkkejä ulkopuolisiin verkkokauppoihin, joista tuotteet voi ostaa</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            3. Affiliate-toiminta ja kaupallinen yhteistyö
          </h2>
          <p className="text-gray-700 mb-4">
            Lahjatarpeeseen toimii affiliate-markkinoinnin periaatteella:
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li>Sivustolla olevat tuotelinkit ovat pääsääntöisesti affiliate-linkkejä</li>
            <li>Kun klikkaat tuotelinkkiä ja teet ostoksen, saatamme saada pienen komission</li>
            <li>Tämä ei vaikuta tuotteen hintaan sinulle</li>
            <li>Yhteistyökumppaneitamme ovat mm. Adtraction-verkostoon kuuluvat verkkokaupat</li>
          </ul>
          <p className="text-gray-700 mt-4">
            Affiliate-tulot mahdollistavat sivuston ylläpidon ja kehittämisen.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            4. Tekoälyn käyttö (Paju-chatbot)
          </h2>
          <p className="text-gray-700 mb-4">
            Paju-lahja-apuri on tekoälypohjainen palvelu. Käyttäessäsi chatbotia huomioi:
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li>Tekoäly voi antaa epätarkkoja tai virheellisiä suosituksia</li>
            <li>Tarkista aina tuotetiedot verkkokaupan sivuilta ennen ostopäätöstä</li>
            <li>Älä jaa chatbotille arkaluontoisia henkilötietoja</li>
            <li>Chatbotin vastaukset eivät ole ammatillista neuvontaa</li>
            <li>Emme vastaa tekoälyn antamien suositusten soveltuvuudesta tarpeisiisi</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            5. Vastuunrajoitus
          </h2>
          <p className="text-gray-700 mb-4">
            <strong>Tärkeää:</strong> Lahjatarpeeseen ei ole verkkokauppa eikä myy tuotteita suoraan.
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li>Emme vastaa ulkopuolisten verkkokauppojen tuotteista, niiden laadusta tai kuvauksista</li>
            <li>Emme vastaa tuotteiden saatavuudesta, hinnoista tai hinnanmuutoksista</li>
            <li>Emme vastaa toimituksista, palautuksista tai asiakaspalvelusta</li>
            <li>Suosittelemme tutustumaan kunkin verkkokaupan omiin ehtoihin ennen ostopäätöstä</li>
            <li>Kaikki reklamaatiot tulee osoittaa suoraan kyseiselle verkkokaupalle</li>
          </ul>
          <p className="text-gray-700 mt-4">
            Sivusto tarjotaan &quot;sellaisena kuin se on&quot; ilman takuita. Emme vastaa sivuston
            käytöstä mahdollisesti aiheutuvista vahingoista.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            6. Tuotetiedot ja hinnat
          </h2>
          <p className="text-gray-700">
            Sivustolla näkyvät tuotetiedot ja hinnat haetaan automaattisesti kumppaniverkkokauppojen
            rajapinnoista. Pyrimme pitämään tiedot ajantasaisina, mutta emme voi taata niiden
            oikeellisuutta. Lopullinen hinta ja tuotetiedot määräytyvät aina verkkokaupan sivuilla
            ostoshetkellä.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            7. Immateriaalioikeudet
          </h2>
          <p className="text-gray-700 mb-4">
            Kaikki sivuston sisältö, mukaan lukien:
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li>Tekstit, artikkelit ja kuvaukset</li>
            <li>Paju-hahmo ja siihen liittyvät grafiikat</li>
            <li>Sivuston ulkoasu ja rakenne</li>
            <li>Logot ja tavaramerkit</li>
          </ul>
          <p className="text-gray-700 mt-4">
            ovat Lahjatarpeeseen omaisuutta tai käytetty oikeudenhaltijoiden luvalla.
            Sisällön kopiointi, jakaminen tai muu kaupallinen käyttö ilman kirjallista lupaa on kielletty.
            Tuotekuvat ovat verkkokauppojen omaisuutta.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            8. Kielletty käyttö
          </h2>
          <p className="text-gray-700 mb-4">
            Sivuston käytössä on kiellettyä:
          </p>
          <ul className="list-disc pl-6 text-gray-700 space-y-2">
            <li>Sivuston sisällön automaattinen kopiointi tai scraping</li>
            <li>Palvelun häirintä tai ylikuormitus</li>
            <li>Väärinkäytökset chatbot-palvelussa</li>
            <li>Lainvastainen toiminta</li>
            <li>Sivuston käyttö kaupallisiin tarkoituksiin ilman lupaa</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            9. Evästeet ja tietosuoja
          </h2>
          <p className="text-gray-700">
            Sivusto käyttää evästeitä ja muita seurantateknologioita. Lisätietoja tietojen
            keräämisestä ja käsittelystä löydät{' '}
            <Link href="/tietosuojaseloste" className="text-primary-600 hover:text-primary-700">
              tietosuojaselosteestamme
            </Link>.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            10. Muutokset käyttöehtoihin
          </h2>
          <p className="text-gray-700">
            Pidätämme oikeuden muuttaa näitä käyttöehtoja milloin tahansa. Merkittävistä muutoksista
            ilmoitetaan sivustolla. Palvelun käytön jatkaminen muutosten jälkeen katsotaan
            muutettujen ehtojen hyväksymiseksi. Suosittelemme tarkistamaan käyttöehdot säännöllisesti.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            11. Sovellettava laki ja riitojen ratkaisu
          </h2>
          <p className="text-gray-700">
            Näihin käyttöehtoihin sovelletaan Suomen lakia. Mahdolliset erimielisyydet pyritään
            ratkaisemaan ensisijaisesti neuvotteluteitse. Kuluttajalla on oikeus saattaa asia
            kuluttajariitalautakunnan käsiteltäväksi.
          </p>
        </section>

        <section>
          <h2 className="text-2xl font-semibold text-secondary-900 mb-4">
            12. Yhteystiedot
          </h2>
          <p className="text-gray-700">
            Käyttöehtoihin liittyvissä kysymyksissä ota yhteyttä:
            <br />
            <a href="mailto:lahjatarpeeseen@gmail.com" className="text-primary-600 hover:text-primary-700">
              lahjatarpeeseen@gmail.com
            </a>
          </p>
        </section>
      </div>
    </main>
  );
}
