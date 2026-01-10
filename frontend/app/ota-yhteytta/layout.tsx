import { ReactNode } from 'react';

export const metadata = {
  title: 'Ota yhteyttä - Lähetä viesti',
  description: 'Ota yhteyttä Lahjatarpeeseen-tiimiin. Lähetä meille kysymyksiä, palautetta tai yhteistyöehdotuksia. Vastaamme mielellämme!',
  keywords: ['ota yhteyttä', 'yhteydenotto', 'palaute', 'yhteistyö'],
  openGraph: {
    title: 'Ota yhteyttä | Lahjatarpeeseen',
    description: 'Lähetä meille viesti kysymysten, palautteen tai yhteistyöehdotusten merkeissä.',
    url: 'https://lahjatarpeeseen.fi/ota-yhteytta',
  },
  alternates: {
    canonical: 'https://lahjatarpeeseen.fi/ota-yhteytta',
  },
};

interface ContactLayoutProps {
  children: ReactNode;
}

export default function ContactLayout({ children }: ContactLayoutProps) {
  return children;
}