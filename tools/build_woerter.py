#!/usr/bin/env python3
"""Build woerter.h from a curated first-grade German syllable list.

Each entry is a hyphenated split. 1–4 syllables. Duplicates (same letters,
case-insensitive) are dropped. Existing classroom words are kept.
"""

from __future__ import annotations

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "woerter.h")

# Hyphenated syllable splits. Nouns start with a capital letter.
RAW = r"""
Ma-ma
O-ma
La-ma
E-sel
E-mu
A-ra
Wa-le
Am-sel
Ro-se
Was-ser
Mes-ser
Ses-sel
Rol-ler
Mur-mel
Sem-mel
Li-mo
Som-mer
Wol-le
Wel-le
Wil-le
Ras-sel
A-lar
Ma-ler
Le-ser
La-ser
Mo-ser
Rol-le
Ril-le
Mul-le
Ar-me
Ro-sa
Li-la
Li-ra
Rum-mel
Se-sam
So-lo
So-lar
Mo-ral
O-ral
Mar-mor
Mas-se
Mes-se
Ras-se
im-mer
al-le
al-les
Si-lo
Sa-me
Ul-me
Er-le
Mer-le
Le-o
Li-sa
Mi-mi
E-mil
Re-mus
Su-mer
La-le
Mu-ma
Wa-ma
Lu-ma
Mo-la
Su-ma
Wu-ma
Ru-ma
Mi-la
Li-su
So-mu
Wo-mu
Ro-mu
Ma-su
Sa-mo
Ru-li
Wo-si
Me-ro
Lu-so
Sa-wi
Re-mo
Lo-ra
So-ra
Mu-ra
Wi-ra
Su-ri
Mo-si
Ra-wo
Le-wa
Se-wa
Wi-so
Lu-ri
Ma-ro
Se-ro
Wi-lu
Ra-su
Mo-wu
Su-lo
Sa-la-mi
Ur-o-ma
O-a-se
Mi-mo-se
A-ro-ma
A-lo-e
Ma-ri-o
E-li-sa
E-li-as
Lu-i-sa
Lu-i-se
Sa-mu-el
Ma-ri-a
Mi-ri-am
Sa-mi-ra
Ro-me-o
A-mi-ra
El-mi-ra
Sa-ma-ra
So-la-ra
Me-lo-ra
Mo-ra-le
Sa-me-ro
Wi-sa-me
Ra-me-so
Lu-sa-me
Me-lo-sa
So-mi-ra
O-pa
Pa-pa
O-le
Ho-se
Na-se
To-ma-te
Sa-lat
So-fa
Ha-se
Na-me
No-te
O-fen
Tas-se
Tel-ler
Son-ne
Ta-ge
Na-del
Nu-del
Ho-nig
Ha-sen
Ha-nu
Le-na
Le-on
Le-ni
Li-na
Li-nus
Lu-ka
Lu-na
Lu-lu
Mi-la
Mi-a
Ma-ra
Ma-ri
Ma-le
Ma-le
Ma-the
Ma-nu
Mo-na
Mo-ritz
Ni-na
Ni-lo
No-ra
No-ah
O-li
O-li-ver
Ra-fa
Re-ne
Ro-mi
Sa-ra
Si-na
Si-mon
Ti-mo
Ti-na
To-bi
To-mas
U-li
U-we
An-na
An-ne
An-ti
El-sa
El-la
Em-ma
Er-na
Es-ther
Han-na
Han-nes
Hen-ri
In-a
In-es
Ja-na
Ja-ni
Jo-na
Jo-nas
Ju-le
Ju-li-a
Ka-rin
Ka-ti
La-ra
La-ris-sa
Le-a
Le-na
Ma-ja
Ma-ra
Me-la-nie
Mi-ra
Ne-le
Ni-na
Sa-ra
Su-san
Ti-mo
U-ta
A-dam
A-lex
E-rik
E-rik
Fa-bian
Fe-lix
Ja-kob
Ju-lius
Le-on
Lu-kas
Ma-rio
Ma-xim
Mo-ritz
Ni-klas
No-ah
O-skar
Paul
Phi-lipp
Ti-mo
To-bi-as
A-bend
A-mei-se
Am-pel
A-na-nas
Ap-fel
Au-ge
Au-to
Ba-by
Ba-de
Ba-den
Bal-kon
Ba-na-ne
Bä-cker
Bä-ren
Bauch
Bau-er
Baum
Be-cher
Bee-re
Bei-ne
Be-sen
Beu-tel
Biene
Bir-ne
Blu-me
Bo-den
Bo-te
Bra-ten
Bre-zel
Bril-le
Brot
Brü-cke
Buch
Bü-cher
Bü-gel
Burg
But-ter
Dach
Da-men
De-ckel
De-cke
Di-no
Do-se
Do-sen
Dra-che
Du-sche
Ei-er
Ei-mer
Ei-sel
Ei-che
Ei-dech-se
Ei-er
Ei-le
Ei-mer
Ei-sen
Eis
En-te
En-ten
Er-de
Er-dbee-re
E-sel
Eu-le
Fa-den
Fah-ne
Fahr-rad
Fal-ter
Fa-mi-li-e
Far-be
Far-ben
Fa-sching
Fe-der
Fe-der
Fei-ge
Fels
Fens-ter
Fe-ri-en
Fer-se
Fes-sel
Fest
Feu-er
Fie-ber
Film
Fin-ger
Fisch
Fla-sche
Fle-der-maus
Flie-ge
Floh
Flö-te
Flü-gel
Fluss
Fo-to
Frau
Freu-de
Frosch
Frucht
Fuchs
Fü-ße
Ga-bel
Gans
Gar-ten
Gei-ge
Geld
Ge-mü-se
Ge-schenk
Ge-sicht
Gir-lan-de
Git-ter
Glas
Glo-cke
Gold
Gras
Grü-ße
Gur-ke
Ha-fen
Ha-gel
Hahn
Hai
Ha-ken
Hals
Ham-mer
Ham-ster
Hand
Ha-se
Hau-be
Haus
He-bel
He-fe
Heft
Hei-de
Hei-mat
Hei-zung
Held
Hemd
Hen-ne
Herbst
Herd
Heu
Heu-te
Him-mel
Hirsch
Ho-bel
Ho-nig
Ho-se
Ho-tel
Huhn
Hum-mel
Hund
Hü-te
Hüt-te
I-gel
I-glu
Im-ker
In-sel
Jacke
Jagd
Ja-gu-ar
Jahr
Ja-cke
Jeep
Jo-ghurt
Jun-ge
Ju-wel
Kä-fer
Kä-fig
Ka-kao
Kak-tus
Ka-me-ra
Kamm
Kan-ne
Ka-nin-chen
Ka-nu
Kap-pe
Ka-ri-bu
Kar-te
Kar-tof-fel
Kä-se
Kas-se
Kat-ze
Kau-en
Ke-gel
Keh-le
Ker-ze
Kes-sel
Ket-te
Keu-le
Kind
Kin-der
Ki-no
Kir-che
Kir-sche
Kis-sen
Kis-te
Kla-vier
Klee
Kleid
Klei-ster
Kno-chen
Knopf
Ko-ala
Koch
Kof-fer
Kohl
Korb
Korn
Kra-gen
Kran
Kreis
Kro-ko-dil
Kro-ne
Kü-che
Ku-chen
Ku-gel
Kuh
Kü-he
Kü-ken
Kuss
La-chen
La-den
La-ger
Lam-pe
Land
La-tern-e
Latz
Laub
Lau-fen
Lau-ne
Le-ben
Le-cker
Le-der
Le-go
Leh-ne
Leh-rer
Lei-ne
Lei-ter
Le-sen
Leu-te
Licht
Lied
Lie-be
Li-lie
Li-mo
Li-ne-al
Lip-pe
List
Loch
Löf-fel
Lohn
Lo-kal
Lo-re
Lö-we
Luft
Lu-pe
Lurch
Ma-chen
Mäd-chen
Ma-gen
Mais
Ma-le
Ma-len
Ma-ma
Mann
Man-tel
Map-pe
Mär-chen
Markt
Ma-schi-ne
Maske
Mast
Mau-er
Maul
Maus
Mäu-se
Meer
Mehl
Mei-le
Mei-se
Me-lo-ne
Mensch
Mes-ser
Milch
Mi-ne
Mi-nus
Mit-te
Mö-bel
Mo-nat
Mond
Moos
Mo-ped
Mo-tor
Mot-te
Mö-we
Mü-cke
Mü-de
Mund
Mu-schel
Mu-sik
Mu-tter
Na-se
Na-tur
Ne-bel
Nest
Netz
Neu
neun
Ni-sche
No-te
Nu-del
Nuss
O-ben
Obst
O-fen
Ohr
O-ma
O-pa
O-ran-ge
Ost
Ot-ter
Paar
Pa-ket
Pa-last
Pal-me
Pa-pa
Pa-pier
Pap-pel
Park
Par-ty
Pau-ke
Pau-se
Pech
Pe-dal
Pelz
Pen-del
Per-le
Pfad
Pfan-ne
Pfau
Pfeffer
Pferd
Pflan-ze
Pflau-me
Pfo-te
Pilz
Pin-sel
Pi-rat
Piz-za
Pla-net
Plat-te
Platz
Po-kal
Pol
Po-li-ce
Pom-mes
Po-ny
Post
Preis
Pul-ver
Pult
Pum-pe
Pup-pe
Puz-zle
Qua-lle
Quark
Quatsch
Quel-le
Ra-be
Rad
Ra-dio
Rah-men
Rak-ete
Rand
Rasen
Ras-sel
Rat-te
Rau-pe
Rau-te
Re-be
Re-chen
Re-gen
Reh
Rei-fen
Rei-he
Rei-se
Rei-ter
Ren-nen
Rest
Ret-ter
Rhy-thmus
Rich-tung
Rie-se
Rind
Ring
Rin-ne
Rip-pe
Rit-ter
Ro-be
Ro-bo-ter
Rock
Ro-del
Ro-se
Ros-si-ne
Rost
Rü-be
Rü-cken
Ru-der
Ruf
Ru-he
Rumpf
Rund
Rüs-sel
Saal
Sa-che
Saft
Sä-ge
Sah-ne
Saite
Sa-lat
Salz
Sa-men
Sand
Sän-ger
Sarg
Sat-tel
Satz
Sau-er
Schaf
Scha-le
Schal
Schat-ten
Schau-fel
Schau-kel
Schei-be
Sche-re
Schi
Schiff
Schild
Schirm
Schlaf
Schlan-ge
Schlauch
Schlit-ten
Schloss
Schlüs-sel
Schmet-ter-ling
Schnee
Schuh
Schu-he
Schu-le
Schü-ler
Schüs-sel
Schwan
Schwanz
Schwein
See
See-hund
Se-gel
Se-hen
Sei-fe
Seil
Sei-te
Senf
Ses-sel
Si-chel
Sie-ben
Sil-ber
Sin-gen
Sit-zen
Skat
Socke
So-fa
Sohn
Som-mer
Son-ne
Spa-ten
Spatz
Specht
Spei-se
Spie-gel
Spiel
Spin-ne
Spit-ze
Sport
Spur
Stall
Stamm
Star
Stark
Staub
Steg
Stein
Stern
Stie-fel
Stift
Stirn
Stock
Stoff
Storch
Stoß
Stra-ße
Strauch
Strauß
Stroh
Strom
Strumpf
Stu-be
Stuhl
Stunde
Sturm
Su-che
Sumpf
Sup-pe
Süß
Ta-fel
Tag
Tal
Tan-ne
Tan-te
Tanz
Ta-sche
Tas-se
Tau
Tau-be
Tau-cher
Tee
Teich
Teig
Teil
Tel-ler
Tem-pel
Tep-pich
The-ke
Tier
Tiger
Tin-te
Tisch
Toch-ter
To-ma-te
Ton
Topf
Tor
Tor-te
Tra-gen
Tram
Trau-be
Traum
Trep-pe
Trick
Trin-ken
Trom-mel
Trop-fen
Tuch
Tul-pe
Turm
Tü-te
U-fer
Uhr
U-hu
Um-hang
Un-kel
Un-ter
Ur-laub
Va-se
Va-ter
Veil-chen
Ve-lo
Ve-nus
Vo-gel
Vö-gel
Wa-be
Wa-che
Wa-fel
Wa-gen
Wald
Wal
Wand
Wan-ge
Wan-ne
Wap-pen
Warm
War-ten
Wasch
Wä-sche
Was-ser
Wat-te
We-cker
Weg
We-hen
Weih-nacht
Wein
Wei-de
Wei-zen
Wel-le
Welt
Wen-den
Wes-pe
Wes-te
Wet-ter
Wie-se
Wild
Wind
Win-kel
Win-ter
Wip-pe
Wir-bel
Wirt
Wi-schen
Wolf
Wol-ke
Wol-le
Wort
Wun-de
Wurst
Wür-fel
Wur-zel
Zahl
Zahn
Zan-ge
Zaun
Ze-bra
Zeh
Zehn
Zeich-nen
Zei-ger
Zeit
Zelt
Zet-tel
Zie-ge
Zie-gel
Ziel
Zim-mer
Zimt
Zir-kel
Zir-kus
Zitro-ne
Zoo
Zopf
Zucker
Zug
Zun-ge
Zwei
Zwerg
Zwie-bel
Zylin-der
gut
rot
blau
grün
gelb
klein
groß
warm
kalt
nass
satt
lieb
laut
leis
neu
alt
rund
bunt
hell
dunkel
schnell
langsam
lesen
malen
laufen
rufen
suchen
waschen
spielen
singen
tanzen
kochen
baden
reiten
sehen
hören
geben
nehmen
kommen
gehen
stehen
sitzen
liegen
helfen
holen
legen
sagen
fragen
zeigen
öffnen
schließen
Eis
Ei
Au
Schuh
Schal
Schaf
Buch
Bauch
Tuch
Dach
Fach
Koch
Loch
Noch
Doch
Mich
Dich
Sich
Fisch
Tisch
Frosch
Milch
Licht
Nacht
Recht
Sicht
Wacht
Acht
Busch
Hirsch
Mensch
Wunsch
Kirsch
Krach
Blech
Pech
Rauch
Lauch
Bauch
Hauch
Schaum
Baum
Raum
Traum
Zaum
Saum
Kaum
Haus
Maus
Laus
Raus
Raupe
Mauer
Bauer
sauer
laufen
kaufen
schauen
bauen
hauen
trauen
Auge
Auto
Pause
Laune
Sauna
Daune
Faust
Haut
Laut
Kraut
Braut
Eis
Ei
Drei
Zwei
Bei
Sei
Ei-er
Seife
Leiter
Reise
Seite
Leine
Meise
Weide
Beine
Eimer
Eisen
Eiche
Feier
Geige
Heide
Heimat
Keil
Leim
Meile
Neid
Reis
Seil
Teil
Wein
Zeit
zeigen
reisen
heißen
beißen
reißen
Eule
Leute
heute
Beutel
Freude
Scheune
Keule
Beule
Euter
Heu
neu
neun
teuer
Feuer
Scheu
treu
Käse
Käfer
Bären
Bäcker
Wäsche
Säge
Äpfel
Ähre
Ärmel
Käfig
Mädchen
Märchen
nähen
zählen
wählen
schälen
träge
Käse
Löwe
Möwe
Löwe
Öl
Öfen
hören
schön
böse
Möbel
Löffel
Höhle
Röhre
Kröte
Möhre
Vögel
öffnen
Hüte
Tüte
Kühe
müde
Mücke
süß
Füße
Grüße
Bücher
Rücken
Rübe
Rüssel
Würfel
Hütte
Küche
Küken
Brücke
Schüler
Schlüssel
Schüssel
für
Tür
grün
fünf
über
üben
fühlen
führen
rühren
Blüte
Blume
Blatt
Bluse
Block
Blitz
blau
Brot
Brief
Brille
Bruder
Brunnen
Buch
Burg
Butter
Ball
Bank
Bär
Bauch
Baum
Beere
Bein
Berg
Bett
Biene
Bild
Birne
Blatt
Bock
Boden
Bogen
Boot
Dose
Dach
Dame
Dachs
Dattel
Decke
Deckel
Delfin
Diele
Dino
Dorf
Dorn
Dose
Drache
Draht
Drei
Dusche
Düne
Dünger
Feder
Fahne
Farbe
Fass
Faust
Feder
Feier
Feld
Fels
Fenster
Ferien
Fest
Feuer
Fieber
Film
Finger
Fisch
Flasche
Fliege
Floh
Flöte
Flügel
Fluss
Foto
Frau
Freude
Frosch
Fuchs
Fuß
Füße
Gabel
Gans
Garten
Geige
Geld
Gemüse
Geschenk
Gesicht
Glas
Glocke
Gold
Gras
Gurke
Haar
Hafen
Hahn
Hai
Haken
Hals
Hammer
Hamster
Hand
Hase
Haube
Haus
Heft
Held
Hemd
Henne
Herbst
Herd
Herz
Heu
Himmel
Hirsch
Honig
Hose
Huhn
Hummel
Hund
Hut
Hüte
Hütte
Igel
Iglu
Insel
Jacke
Jahr
Junge
Käfer
Käfig
Kaktus
Kamm
Kanne
Kanu
Kappe
Karte
Käse
Katze
Kerze
Kessel
Kette
Kind
Kino
Kirche
Kirsche
Kissen
Kiste
Klavier
Kleid
Knochen
Knopf
Koch
Koffer
Kohl
Korb
Korn
Kragen
Kran
Kreis
Krone
Küche
Kuchen
Kugel
Kuh
Kühe
Küken
Lampe
Land
Laub
Leiter
Licht
Lied
Liebe
Lilie
Limo
Lippe
Loch
Löffel
Löwe
Luft
Lupe
Magen
Mais
Mama
Mann
Mantel
Mappe
Mauer
Maus
Mäuse
Meer
Mehl
Meise
Melone
Milch
Mond
Möwe
Mücke
Mund
Muschel
Musik
Mutter
Nase
Nebel
Nest
Netz
Note
Nudel
Nuss
Ofen
Ohr
Oma
Opa
Otter
Paket
Palme
Papa
Papier
Park
Party
Pause
Perle
Pfanne
Pfau
Pferd
Pflanze
Pflaume
Pfote
Pilz
Pinsel
Pirat
Pizza
Planet
Platte
Platz
Pokal
Pony
Post
Pumpe
Puppe
Puzzle
Rabe
Rad
Radio
Rahmen
Rakete
Rasen
Ratte
Raupe
Regen
Reh
Reifen
Reise
Reiter
Riese
Rind
Ring
Ritter
Roboter
Rock
Rodel
Rose
Rübe
Rücken
Ruhe
Salat
Salz
Samen
Sand
Sattel
Schaf
Schal
Schale
Schaufel
Schaukel
Scheibe
Schere
Schiff
Schild
Schirm
Schlange
Schlitten
Schloss
Schlüssel
Schnee
Schuh
Schule
Schüler
Schüssel
Schwan
Schwein
See
Segel
Seife
Seil
Seite
Sessel
Socke
Sofa
Sohn
Sommer
Sonne
Spaten
Spatz
Spiegel
Spiel
Spinne
Spitze
Sport
Stall
Stein
Stern
Stiefel
Stift
Stock
Storch
Straße
Stroh
Strom
Strumpf
Stube
Stuhl
Stunde
Sturm
Suppe
Tafel
Tag
Tal
Tanne
Tante
Tanz
Tasche
Tasse
Taube
Tee
Teich
Teller
Teppich
Tiger
Tinte
Tisch
Tochter
Tomate
Topf
Tor
Torte
Traube
Traum
Treppe
Trommel
Tropfen
Tuch
Tulpe
Turm
Tüte
Ufer
Uhr
Uhu
Urlaub
Vase
Vater
Vogel
Vögel
Wagen
Wald
Wal
Wand
Wange
Wanne
Wäsche
Wasser
Watte
Wecker
Weg
Wein
Weide
Welle
Welt
Wespe
Weste
Wetter
Wiese
Wind
Winter
Wippe
Wolf
Wolke
Wolle
Wort
Wurst
Würfel
Wurzel
Zahl
Zahn
Zange
Zaun
Zebra
Zeh
Zeit
Zelt
Zettel
Ziege
Ziegel
Ziel
Zimmer
Zimt
Zirkus
Zitrone
Zoo
Zopf
Zucker
Zug
Zunge
Zwiebel
Qualle
Quark
Quelle
Quiz
Xylofon
Yacht
Yoga
Yak
Clown
Computer
Cello
Couch
Creme
Vanille
Vulkan
Vase
Vater
Vogel
Chor
Chaos
Christ
Fuchs
Luchs
Wachs
Axt
Hexe
Nixe
Taxi
Boxer
Mix
Text
Max
Quirl
Quadrat
Aquarium
Straße
Fuß
Füße
süß
groß
Grüße
heiß
weiß
beißen
heißen
reißen
Maß
Stoß
Strauß
""".strip().splitlines()


# Explicit syllable splits for words that were listed without hyphens.
SPLITS = {
    "reisen": "rei-sen",
    "scheune": "Scheu-ne",
    "beule": "Beu-le",
    "dame": "Da-me",
    "julia": "Ju-li-a",
    "paul": "Paul",
    "biene": "Bie-ne",
    "brot": "Brot",
    "buch": "Buch",
    "burg": "Burg",
    "butter": "But-ter",
    "dach": "Dach",
    "eis": "Eis",
    "fels": "Fels",
    "fest": "Fest",
    "film": "Film",
    "fisch": "Fisch",
    "floh": "Floh",
    "fluss": "Fluss",
    "frau": "Frau",
    "frosch": "Frosch",
    "frucht": "Frucht",
    "fuchs": "Fuchs",
    "gans": "Gans",
    "geld": "Geld",
    "glas": "Glas",
    "gold": "Gold",
    "gras": "Gras",
    "hahn": "Hahn",
    "hai": "Hai",
    "hals": "Hals",
    "hand": "Hand",
    "haus": "Haus",
    "heft": "Heft",
    "held": "Held",
    "hemd": "Hemd",
    "herbst": "Herbst",
    "herd": "Herd",
    "heu": "Heu",
    "hirsch": "Hirsch",
    "huhn": "Huhn",
    "hund": "Hund",
    "jacke": "Ja-cke",
    "jagd": "Jagd",
    "jahr": "Jahr",
    "jeep": "Jeep",
    "kamm": "Kamm",
    "kind": "Kind",
    "klee": "Klee",
    "kleid": "Kleid",
    "knopf": "Knopf",
    "koch": "Koch",
    "kohl": "Kohl",
    "korb": "Korb",
    "korn": "Korn",
    "kran": "Kran",
    "kuh": "Kuh",
    "kuss": "Kuss",
    "land": "Land",
    "latz": "Latz",
    "laub": "Laub",
    "licht": "Licht",
    "lied": "Lied",
    "lineal": "Li-ne-al",
    "list": "List",
    "loch": "Loch",
    "lohn": "Lohn",
    "luft": "Luft",
    "lurch": "Lurch",
    "mais": "Mais",
    "mann": "Mann",
    "maske": "Mas-ke",
    "mast": "Mast",
    "maul": "Maul",
    "maus": "Maus",
    "meer": "Meer",
    "mehl": "Mehl",
    "milch": "Milch",
    "mond": "Mond",
    "moos": "Moos",
    "mund": "Mund",
    "nest": "Nest",
    "netz": "Netz",
    "neu": "neu",
    "neun": "neun",
    "nuss": "Nuss",
    "obst": "Obst",
    "ohr": "Ohr",
    "orange": "O-ran-ge",
    "ost": "Ost",
    "paar": "Paar",
    "park": "Park",
    "party": "Par-ty",
    "pech": "Pech",
    "pelz": "Pelz",
    "pfad": "Pfad",
    "pfau": "Pfau",
    "pfeffer": "Pfef-fer",
    "pferd": "Pferd",
    "pilz": "Pilz",
    "pizza": "Piz-za",
    "platz": "Platz",
    "pol": "Pol",
    "police": "Po-li-ce",
    "post": "Post",
    "preis": "Preis",
    "pult": "Pult",
    "puzzle": "Puz-zle",
    "quark": "Quark",
    "quatsch": "Quatsch",
    "rad": "Rad",
    "rand": "Rand",
    "rasen": "Ra-sen",
    "reh": "Reh",
    "rest": "Rest",
    "rhythmus": "Rhyth-mus",
    "rind": "Rind",
    "ring": "Ring",
    "rock": "Rock",
    "rost": "Rost",
    "ruf": "Ruf",
    "rumpf": "Rumpf",
    "rund": "rund",
    "saal": "Saal",
    "saft": "Saft",
    "saite": "Sai-te",
    "salz": "Salz",
    "sand": "Sand",
    "sarg": "Sarg",
    "satz": "Satz",
    "schaf": "Schaf",
    "schal": "Schal",
    "schi": "Schi",
    "schiff": "Schiff",
    "schild": "Schild",
    "schirm": "Schirm",
    "schlaf": "Schlaf",
    "schlauch": "Schlauch",
    "schloss": "Schloss",
    "schnee": "Schnee",
    "schuh": "Schuh",
    "schwan": "Schwan",
    "schwanz": "Schwanz",
    "schwein": "Schwein",
    "see": "See",
    "seil": "Seil",
    "senf": "Senf",
    "silber": "Sil-ber",
    "skat": "Skat",
    "socke": "So-cke",
    "sohn": "Sohn",
    "spatz": "Spatz",
    "specht": "Specht",
    "spiel": "Spiel",
    "sport": "Sport",
    "spur": "Spur",
    "stall": "Stall",
    "stamm": "Stamm",
    "star": "Star",
    "stark": "stark",
    "staub": "Staub",
    "steg": "Steg",
    "stein": "Stein",
    "stern": "Stern",
    "stift": "Stift",
    "stirn": "Stirn",
    "stock": "Stock",
    "stoff": "Stoff",
    "storch": "Storch",
    "stoß": "Stoß",
    "straße": "Stra-ße",
    "strauch": "Strauch",
    "strauß": "Strauß",
    "stroh": "Stroh",
    "strom": "Strom",
    "strumpf": "Strumpf",
    "stuhl": "Stuhl",
    "stunde": "Stun-de",
    "sturm": "Sturm",
    "sumpf": "Sumpf",
    "süß": "süß",
    "tag": "Tag",
    "tal": "Tal",
    "tanz": "Tanz",
    "tau": "Tau",
    "tee": "Tee",
    "teich": "Teich",
    "teig": "Teig",
    "teil": "Teil",
    "tier": "Tier",
    "tiger": "Ti-ger",
    "tisch": "Tisch",
    "ton": "Ton",
    "topf": "Topf",
    "tor": "Tor",
    "tram": "Tram",
    "traum": "Traum",
    "trick": "Trick",
    "tuch": "Tuch",
    "turm": "Turm",
    "uhr": "Uhr",
    "uhu": "U-hu",
    "wal": "Wal",
    "wald": "Wald",
    "wand": "Wand",
    "warm": "warm",
    "wasch": "wasch",
    "lappen": "Lap-pen",
    "tennis": "Ten-nis",
    "krahe": "Krä-he",
    "krähe": "Krä-he",
    "kirschbaum": "Kirsch-baum",
    "streicheln": "strei-cheln",
    "marmelade": "Mar-me-la-de",
    "schokolade": "Scho-ko-la-de",
    "familie": "Fa-mi-li-e",
    "regenbogen": "Re-gen-bo-gen",
    "kindergarten": "Kin-der-gar-ten",
    "marienkäfer": "Ma-ri-en-kä-fer",
    "sonnenblume": "Son-nen-blu-me",
    "wassermelone": "Was-ser-me-lo-ne",
    "feuerwehr": "Feu-er-wehr",
    "schmetterling": "Schmet-ter-ling",
    "lehrerin": "Leh-re-rin",
    "erdbeere": "Erd-bee-re",
    "himbeere": "Him-bee-re",
    "ananas": "A-na-nas",
    "tomate": "To-ma-te",
    "banane": "Ba-na-ne",
    "kamera": "Ka-me-ra",
    "krokodil": "Kro-ko-dil",
    "laterne": "La-ter-ne",
    "paprika": "Pa-pri-ka",
    "karotte": "Ka-rot-te",
    "zitronen": "Zi-tro-nen",
    "weg": "Weg",
    "wein": "Wein",
    "welt": "Welt",
    "wild": "Wild",
    "wind": "Wind",
    "wirt": "Wirt",
    "wolf": "Wolf",
    "wort": "Wort",
    "wurst": "Wurst",
    "zahl": "Zahl",
    "zahn": "Zahn",
    "zaun": "Zaun",
    "zeh": "Zeh",
    "zehn": "zehn",
    "zeit": "Zeit",
    "zelt": "Zelt",
    "ziel": "Ziel",
    "zimt": "Zimt",
    "zoo": "Zoo",
    "zopf": "Zopf",
    "zucker": "Zu-cker",
    "zug": "Zug",
    "zwei": "zwei",
    "zwerg": "Zwerg",
    "yak": "Yak",
    "clown": "Clown",
    "cello": "Cel-lo",
    "couch": "Couch",
    "creme": "Cre-me",
    "chor": "Chor",
    "chaos": "Cha-os",
    "christ": "Christ",
    "luchs": "Luchs",
    "wachs": "Wachs",
    "axt": "Axt",
    "hexe": "He-xe",
    "nixe": "Ni-xe",
    "taxi": "Ta-xi",
    "boxer": "Bo-xer",
    "mix": "Mix",
    "text": "Text",
    "max": "Max",
    "quirl": "Quirl",
    "quadrat": "Qua-drat",
    "aquarium": "A-qua-ri-um",
    "fuß": "Fuß",
    "groß": "groß",
    "heiß": "heiß",
    "weiß": "weiß",
    "maß": "Maß",
    "ei": "Ei",
    "au": "Au",
    "noch": "noch",
    "doch": "doch",
    "mich": "mich",
    "dich": "dich",
    "sich": "sich",
    "nacht": "Nacht",
    "recht": "Recht",
    "sicht": "Sicht",
    "wacht": "Wacht",
    "acht": "acht",
    "busch": "Busch",
    "wunsch": "Wunsch",
    "kirsch": "Kirsch",
    "krach": "Krach",
    "blech": "Blech",
    "rauch": "Rauch",
    "lauch": "Lauch",
    "hauch": "Hauch",
    "schaum": "Schaum",
    "baum": "Baum",
    "raum": "Raum",
    "zaum": "Zaum",
    "saum": "Saum",
    "kaum": "kaum",
    "laus": "Laus",
    "raus": "raus",
    "sauer": "sau-er",
    "laufen": "lau-fen",
    "kaufen": "kau-fen",
    "schauen": "schau-en",
    "bauen": "bau-en",
    "hauen": "hau-en",
    "trauen": "trau-en",
    "faust": "Faust",
    "haut": "Haut",
    "laut": "laut",
    "kraut": "Kraut",
    "braut": "Braut",
    "drei": "drei",
    "bei": "bei",
    "sei": "sei",
    "feier": "Fei-er",
    "keil": "Keil",
    "leim": "Leim",
    "neid": "Neid",
    "reis": "Reis",
    "heißen": "hei-ßen",
    "beißen": "bei-ßen",
    "reißen": "rei-ßen",
    "heute": "heu-te",
    "euter": "Eu-ter",
    "teuer": "teu-er",
    "scheu": "Scheu",
    "treu": "treu",
    "äpfel": "Äp-fel",
    "ähre": "Äh-re",
    "ärmel": "Är-mel",
    "nähen": "nä-hen",
    "zählen": "zäh-len",
    "wählen": "wäh-len",
    "schälen": "schä-len",
    "träge": "trä-ge",
    "öl": "Öl",
    "öfen": "Ö-fen",
    "hören": "hö-ren",
    "schön": "schön",
    "böse": "bö-se",
    "höhle": "Höh-le",
    "röhre": "Röh-re",
    "kröte": "Krö-te",
    "möhre": "Möh-re",
    "öffnen": "öff-nen",
    "für": "für",
    "tür": "Tür",
    "grün": "grün",
    "fünf": "fünf",
    "über": "ü-ber",
    "üben": "ü-ben",
    "fühlen": "füh-len",
    "führen": "füh-ren",
    "rühren": "rüh-ren",
    "blüte": "Blü-te",
    "blume": "Blu-me",
    "blatt": "Blatt",
    "bluse": "Blu-se",
    "block": "Block",
    "blitz": "Blitz",
    "blau": "blau",
    "brief": "Brief",
    "brille": "Bril-le",
    "bruder": "Bru-der",
    "brunnen": "Brun-nen",
    "ball": "Ball",
    "bank": "Bank",
    "bär": "Bär",
    "beere": "Bee-re",
    "bein": "Bein",
    "berg": "Berg",
    "bett": "Bett",
    "bild": "Bild",
    "bock": "Bock",
    "bogen": "Bo-gen",
    "boot": "Boot",
    "dachs": "Dachs",
    "dattel": "Dat-tel",
    "delfin": "Del-fin",
    "diele": "Die-le",
    "dorf": "Dorf",
    "dorn": "Dorn",
    "draht": "Draht",
    "düne": "Dü-ne",
    "dünger": "Dün-ger",
    "fass": "Fass",
    "feld": "Feld",
    "fuß": "Fuß",
    "haar": "Haar",
    "herz": "Herz",
    "hut": "Hut",
    "computer": "Com-pu-ter",
    "vanille": "Va-nil-le",
    "vulkan": "Vul-kan",
    "xylfon": "Xy-lo-fon",
    "xylofon": "Xy-lo-fon",
    "yacht": "Yacht",
    "yoga": "Yo-ga",
    "quiz": "Quiz",
    "gut": "gut",
    "rot": "rot",
    "gelb": "gelb",
    "klein": "klein",
    "kalt": "kalt",
    "nass": "nass",
    "satt": "satt",
    "lieb": "lieb",
    "laut": "laut",
    "leis": "leis",
    "alt": "alt",
    "bunt": "bunt",
    "hell": "hell",
    "dunkel": "dun-kel",
    "schnell": "schnell",
    "langsam": "lang-sam",
    "lesen": "le-sen",
    "malen": "ma-len",
    "laufen": "lau-fen",
    "rufen": "ru-fen",
    "suchen": "su-chen",
    "waschen": "wa-schen",
    "spielen": "spie-len",
    "singen": "sin-gen",
    "tanzen": "tan-zen",
    "kochen": "ko-chen",
    "baden": "ba-den",
    "reiten": "rei-ten",
    "sehen": "se-hen",
    "hören": "hö-ren",
    "geben": "ge-ben",
    "nehmen": "neh-men",
    "kommen": "kom-men",
    "gehen": "ge-hen",
    "stehen": "ste-hen",
    "sitzen": "sit-zen",
    "liegen": "lie-gen",
    "helfen": "hel-fen",
    "holen": "ho-len",
    "legen": "le-gen",
    "sagen": "sa-gen",
    "fragen": "fra-gen",
    "zeigen": "zei-gen",
    "schließen": "schlie-ßen",
    "sauna": "Sau-na",
    "daune": "Dau-ne",
    "schaukel": "Schau-kel",
    "laterne": "La-ter-ne",
    "erdbeere": "Erd-bee-re",
    "fahrrad": "Fahr-rad",
    "familie": "Fa-mi-li-e",
    "fasching": "Fa-sching",
    "fenster": "Fens-ter",
    "ferien": "Fe-ri-en",
    "fledermaus": "Fle-der-maus",
    "fliege": "Flie-ge",
    "flöte": "Flö-te",
    "flügel": "Flü-gel",
    "freude": "Freu-de",
    "garten": "Gar-ten",
    "gemüse": "Ge-mü-se",
    "geschenk": "Ge-schenk",
    "gesicht": "Ge-sicht",
    "girlande": "Gir-lan-de",
    "gitter": "Git-ter",
    "glocke": "Glo-cke",
    "grüße": "Grü-ße",
    "gurke": "Gur-ke",
    "hagel": "Ha-gel",
    "haken": "Ha-ken",
    "hammer": "Ham-mer",
    "hamster": "Ham-ster",
    "hase": "Ha-se",
    "haube": "Hau-be",
    "hebel": "He-bel",
    "hefe": "He-fe",
    "heide": "Hei-de",
    "heimat": "Hei-mat",
    "heizung": "Hei-zung",
    "henne": "Hen-ne",
    "himmel": "Him-mel",
    "hobel": "Ho-bel",
    "honig": "Ho-nig",
    "hotel": "Ho-tel",
    "hummel": "Hum-mel",
    "hüte": "Hü-te",
    "hütte": "Hüt-te",
    "igel": "I-gel",
    "iglu": "I-glu",
    "imker": "Im-ker",
    "insel": "In-sel",
    "jaguar": "Ja-gu-ar",
    "joghurt": "Jo-ghurt",
    "junge": "Jun-ge",
    "juwel": "Ju-wel",
    "käfer": "Kä-fer",
    "käfig": "Kä-fig",
    "kakao": "Ka-ka-o",
    "kaktus": "Kak-tus",
    "kamera": "Ka-me-ra",
    "kanne": "Kan-ne",
    "kaninchen": "Ka-nin-chen",
    "kanu": "Ka-nu",
    "kappe": "Kap-pe",
    "karibu": "Ka-ri-bu",
    "karte": "Kar-te",
    "kartoffel": "Kar-tof-fel",
    "käse": "Kä-se",
    "kasse": "Kas-se",
    "katze": "Kat-ze",
    "kauen": "kau-en",
    "kegel": "Ke-gel",
    "kehle": "Keh-le",
    "kerze": "Ker-ze",
    "kessel": "Kes-sel",
    "kette": "Ket-te",
    "keule": "Keu-le",
    "kinder": "Kin-der",
    "kino": "Ki-no",
    "kirche": "Kir-che",
    "kirsche": "Kir-sche",
    "kissen": "Kis-sen",
    "kiste": "Kis-te",
    "klavier": "Kla-vier",
    "kleister": "Klei-ster",
    "knochen": "Kno-chen",
    "koala": "Ko-a-la",
    "koffer": "Kof-fer",
    "kragen": "Kra-gen",
    "kreis": "Kreis",
    "krokodil": "Kro-ko-dil",
    "krone": "Kro-ne",
    "küche": "Kü-che",
    "kuchen": "Ku-chen",
    "kugel": "Ku-gel",
    "kühe": "Kü-he",
    "küken": "Kü-ken",
    "lachen": "la-chen",
    "laden": "La-den",
    "lager": "La-ger",
    "lampe": "Lam-pe",
    "laterne": "La-ter-ne",
    "laufen": "lau-fen",
    "laune": "Lau-ne",
    "leben": "Le-ben",
    "lecker": "le-cker",
    "leder": "Le-der",
    "lego": "Le-go",
    "lehne": "Leh-ne",
    "lehrer": "Leh-rer",
    "leine": "Lei-ne",
    "leiter": "Lei-ter",
    "lesen": "le-sen",
    "leute": "Leu-te",
    "liebe": "Lie-be",
    "lilie": "Li-lie",
    "lippe": "Lip-pe",
    "löffel": "Löf-fel",
    "lokal": "Lo-kal",
    "lore": "Lo-re",
    "löwe": "Lö-we",
    "lupe": "Lu-pe",
    "machen": "ma-chen",
    "mädchen": "Mäd-chen",
    "magen": "Ma-gen",
    "malen": "ma-len",
    "mantel": "Man-tel",
    "mappe": "Map-pe",
    "märchen": "Mär-chen",
    "markt": "Markt",
    "maschine": "Ma-schi-ne",
    "mauer": "Mau-er",
    "mäuse": "Mäu-se",
    "meile": "Mei-le",
    "meise": "Mei-se",
    "melone": "Me-lo-ne",
    "mensch": "Mensch",
    "messer": "Mes-ser",
    "mine": "Mi-ne",
    "minus": "Mi-nus",
    "mitte": "Mit-te",
    "möbel": "Mö-bel",
    "monat": "Mo-nat",
    "moped": "Mo-ped",
    "motor": "Mo-tor",
    "motte": "Mot-te",
    "möwe": "Mö-we",
    "mücke": "Mü-cke",
    "müde": "mü-de",
    "muschel": "Mu-schel",
    "musik": "Mu-sik",
    "mutter": "Mut-ter",
    "nase": "Na-se",
    "natur": "Na-tur",
    "nebel": "Ne-bel",
    "nische": "Ni-sche",
    "note": "No-te",
    "nudel": "Nu-del",
    "oben": "o-ben",
    "ofen": "O-fen",
    "oma": "O-ma",
    "opa": "O-pa",
    "otter": "Ot-ter",
    "paket": "Pa-ket",
    "palast": "Pa-last",
    "palme": "Pal-me",
    "papa": "Pa-pa",
    "papier": "Pa-pier",
    "pappel": "Pap-pel",
    "pauke": "Pau-ke",
    "pause": "Pau-se",
    "pedal": "Pe-dal",
    "pendel": "Pen-del",
    "perle": "Per-le",
    "pfanne": "Pfan-ne",
    "pflanze": "Pflan-ze",
    "pflaume": "Pflau-me",
    "pfote": "Pfo-te",
    "pinsel": "Pin-sel",
    "pirat": "Pi-rat",
    "planet": "Pla-net",
    "platte": "Plat-te",
    "pokal": "Po-kal",
    "pommes": "Pom-mes",
    "pony": "Po-ny",
    "pulver": "Pul-ver",
    "pumpe": "Pum-pe",
    "puppe": "Pup-pe",
    "qualle": "Qual-le",
    "quelle": "Quel-le",
    "rabe": "Ra-be",
    "radio": "Ra-di-o",
    "rahmen": "Rah-men",
    "rakete": "Ra-ke-te",
    "rassel": "Ras-sel",
    "ratte": "Rat-te",
    "raupe": "Rau-pe",
    "raute": "Rau-te",
    "rebe": "Re-be",
    "rechen": "Re-chen",
    "regen": "Re-gen",
    "reifen": "Rei-fen",
    "reihe": "Rei-he",
    "reise": "Rei-se",
    "reiter": "Rei-ter",
    "rennen": "ren-nen",
    "retter": "Ret-ter",
    "richtung": "Rich-tung",
    "riese": "Rie-se",
    "rinne": "Rin-ne",
    "rippe": "Rip-pe",
    "ritter": "Rit-ter",
    "robe": "Ro-be",
    "roboter": "Ro-bo-ter",
    "rodel": "Ro-del",
    "rose": "Ro-se",
    "rosine": "Ro-si-ne",
    "rübe": "Rü-be",
    "rücken": "Rü-cken",
    "ruder": "Ru-der",
    "ruhe": "Ru-he",
    "rüssel": "Rüs-sel",
    "sache": "Sa-che",
    "säge": "Sä-ge",
    "sahne": "Sah-ne",
    "salat": "Sa-lat",
    "samen": "Sa-men",
    "sänger": "Sän-ger",
    "sattel": "Sat-tel",
    "sauer": "sau-er",
    "schale": "Scha-le",
    "schatten": "Schat-ten",
    "schaufel": "Schau-fel",
    "schaukel": "Schau-kel",
    "scheibe": "Schei-be",
    "schere": "Sche-re",
    "schlange": "Schlan-ge",
    "schlitten": "Schlit-ten",
    "schlüssel": "Schlüs-sel",
    "schmetterling": "Schmet-ter-ling",
    "schuhe": "Schu-he",
    "schule": "Schu-le",
    "schüler": "Schü-ler",
    "schüssel": "Schüs-sel",
    "seehund": "See-hund",
    "segel": "Se-gel",
    "sehen": "se-hen",
    "seife": "Sei-fe",
    "seite": "Sei-te",
    "sessel": "Ses-sel",
    "sichel": "Si-chel",
    "sieben": "sie-ben",
    "singen": "sin-gen",
    "sitzen": "sit-zen",
    "sofa": "So-fa",
    "sommer": "Som-mer",
    "sonne": "Son-ne",
    "spaten": "Spa-ten",
    "speise": "Spei-se",
    "spiegel": "Spie-gel",
    "spinne": "Spin-ne",
    "spitze": "Spit-ze",
    "stiefel": "Stie-fel",
    "straße": "Stra-ße",
    "stube": "Stu-be",
    "suche": "Su-che",
    "suppe": "Sup-pe",
    "tafel": "Ta-fel",
    "tanne": "Tan-ne",
    "tante": "Tan-te",
    "tasche": "Ta-sche",
    "tasse": "Tas-se",
    "taube": "Tau-be",
    "taucher": "Tau-cher",
    "teller": "Tel-ler",
    "tempel": "Tem-pel",
    "teppich": "Tep-pich",
    "theke": "The-ke",
    "tinte": "Tin-te",
    "tochter": "Toch-ter",
    "tomate": "To-ma-te",
    "torte": "Tor-te",
    "tragen": "tra-gen",
    "traube": "Trau-be",
    "treppe": "Trep-pe",
    "trinken": "trin-ken",
    "trommel": "Trom-mel",
    "tropfen": "Trop-fen",
    "tulpe": "Tul-pe",
    "tüte": "Tü-te",
    "ufer": "U-fer",
    "umhang": "Um-hang",
    "unkel": "Un-kel",
    "unter": "un-ter",
    "urlaub": "Ur-laub",
    "vase": "Va-se",
    "vater": "Va-ter",
    "veilchen": "Veil-chen",
    "velo": "Ve-lo",
    "venus": "Ve-nus",
    "vogel": "Vo-gel",
    "vögel": "Vö-gel",
    "wabe": "Wa-be",
    "wache": "Wa-che",
    "wafel": "Wa-fel",
    "wagen": "Wa-gen",
    "wange": "Wan-ge",
    "wanne": "Wan-ne",
    "wappen": "Wap-pen",
    "warten": "war-ten",
    "wäsche": "Wä-sche",
    "wasser": "Was-ser",
    "watte": "Wat-te",
    "wecker": "We-cker",
    "wehen": "we-hen",
    "weihnacht": "Weih-nacht",
    "weide": "Wei-de",
    "weizen": "Wei-zen",
    "welle": "Wel-le",
    "wenden": "wen-den",
    "wespe": "Wes-pe",
    "weste": "Wes-te",
    "wetter": "Wet-ter",
    "wiese": "Wie-se",
    "winkel": "Win-kel",
    "winter": "Win-ter",
    "wippe": "Wip-pe",
    "wirbel": "Wir-bel",
    "wischen": "wi-schen",
    "wolke": "Wol-ke",
    "wolle": "Wol-le",
    "wunde": "Wun-de",
    "würfel": "Wür-fel",
    "wurzel": "Wur-zel",
    "zange": "Zan-ge",
    "zebra": "Ze-bra",
    "zeichnen": "zeich-nen",
    "zeiger": "Zei-ger",
    "zettel": "Zet-tel",
    "ziege": "Zie-ge",
    "ziegel": "Zie-gel",
    "zimmer": "Zim-mer",
    "zirkel": "Zir-kel",
    "zirkus": "Zir-kus",
    "zitrone": "Zi-tro-ne",
    "zunge": "Zun-ge",
    "zwiebel": "Zwie-bel",
    "zylinder": "Zy-lin-der",
    "eier": "Ei-er",
    "eimer": "Ei-mer",
    "eisel": "Ei-sel",
    "eiche": "Ei-che",
    "eidechse": "Ei-dech-se",
    "eile": "Ei-le",
    "eisen": "Ei-sen",
    "ente": "En-te",
    "enten": "En-ten",
    "erde": "Er-de",
    "eule": "Eu-le",
    "faden": "Fa-den",
    "fahne": "Fah-ne",
    "falter": "Fal-ter",
    "farbe": "Far-be",
    "farben": "Far-ben",
    "feder": "Fe-der",
    "feige": "Fei-ge",
    "ferse": "Fer-se",
    "fessel": "Fes-sel",
    "feuer": "Feu-er",
    "fieber": "Fie-ber",
    "finger": "Fin-ger",
    "flasche": "Fla-sche",
    "foto": "Fo-to",
    "gabel": "Ga-bel",
    "geige": "Gei-ge",
    "abend": "A-bend",
    "ameise": "A-mei-se",
    "ampel": "Am-pel",
    "ananas": "A-na-nas",
    "apfel": "Ap-fel",
    "auge": "Au-ge",
    "auto": "Au-to",
    "baby": "Ba-by",
    "bade": "Ba-de",
    "baden": "ba-den",
    "balkon": "Bal-kon",
    "banane": "Ba-na-ne",
    "bäcker": "Bä-cker",
    "bären": "Bä-ren",
    "bauch": "Bauch",
    "bauer": "Bau-er",
    "becher": "Be-cher",
    "beine": "Bei-ne",
    "besen": "Be-sen",
    "beutel": "Beu-tel",
    "birne": "Bir-ne",
    "boden": "Bo-den",
    "bote": "Bo-te",
    "braten": "Bra-ten",
    "brezel": "Bre-zel",
    "brücke": "Brü-cke",
    "bücher": "Bü-cher",
    "bügel": "Bü-gel",
    "damen": "Da-men",
    "deckel": "De-ckel",
    "decke": "De-cke",
    "dino": "Di-no",
    "dose": "Do-se",
    "dosen": "Do-sen",
    "drache": "Dra-che",
    "dusche": "Du-sche",
    "igel": "I-gel",
    "schuhe": "Schu-he",
    "bücher": "Bü-cher",
    "füße": "Fü-ße",
    "kühe": "Kü-he",
    "mäuse": "Mäu-se",
    "vögel": "Vö-gel",
    "öfen": "Ö-fen",
    "bären": "Bä-ren",
    "hüte": "Hü-te",
    "tüte": "Tü-te",
    "säge": "Sä-ge",
    "möwe": "Mö-we",
    "löwe": "Lö-we",
    "käse": "Kä-se",
    "käfer": "Kä-fer",
    "wäsche": "Wä-sche",
    "bäcker": "Bä-cker",
    "äpfel": "Äp-fel",
    "müde": "mü-de",
    "mücke": "Mü-cke",
    "süß": "süß",
    "grüße": "Grü-ße",
    "straße": "Stra-ße",
    "füße": "Fü-ße",
    "schule": "Schu-le",
    "schale": "Scha-le",
    "fisch": "Fisch",
    "tisch": "Tisch",
    "buch": "Buch",
    "bauch": "Bauch",
    "kuchen": "Ku-chen",
    "kirche": "Kir-che",
    "bücher": "Bü-cher",
    "auge": "Au-ge",
    "auto": "Au-to",
    "haus": "Haus",
    "maus": "Maus",
    "eis": "Eis",
    "seife": "Sei-fe",
    "eule": "Eu-le",
    "leute": "Leu-te",
    "oma": "O-ma",
    "opa": "O-pa",
    "mama": "Ma-ma",
    "papa": "Pa-pa",
    "lama": "La-ma",
    "mimi": "Mi-mi",
    "ole": "O-le",
    "limo": "Li-mo",
    "hose": "Ho-se",
    "nase": "Na-se",
    "rose": "Ro-se",
    "tomate": "To-ma-te",
    "salat": "Sa-lat",
    "sofa": "So-fa",
    "esel": "E-sel",
    "igel": "I-gel",
    "ofen": "O-fen",
    "hahn": "Hahn",
    "hund": "Hund",
    "hase": "Ha-se",
    "mond": "Mond",
    "sonne": "Son-ne",
    "stern": "Stern",
    "teller": "Tel-ler",
    "tasse": "Tas-se",
    "nudel": "Nu-del",
    "honig": "Ho-nig",
    "name": "Na-me",
    "note": "No-te",
    "regen": "Re-gen",
    "nase": "Na-se",
    "oma": "O-ma",
    "ente": "En-te",
    "ameise": "A-mei-se",
    "ananas": "A-na-nas",
    "melone": "Me-lo-ne",
    "banane": "Ba-na-ne",
    "tomate": "To-ma-te",
    "salat": "Sa-lat",
    "nudel": "Nu-del",
    "suppe": "Sup-pe",
    "brot": "Brot",
    "milch": "Milch",
    "kakao": "Ka-ka-o",
    "wasser": "Was-ser",
    "limo": "Li-mo",
    "tee": "Tee",
    "eis": "Eis",
    "kuchen": "Ku-chen",
    "torte": "Tor-te",
    "sahne": "Sah-ne",
    "butter": "But-ter",
    "käse": "Kä-se",
    "wurst": "Wurst",
    "apfel": "Ap-fel",
    "birne": "Bir-ne",
    "kirsche": "Kir-sche",
    "pflaume": "Pflau-me",
    "traube": "Trau-be",
    "erdbeere": "Erd-bee-re",
    "himbeere": "Him-bee-re",
    "brombeere": "Brom-bee-re",
    "heidelbeere": "Hei-del-bee-re",
    "karotte": "Ka-rot-te",
    "kartoffel": "Kar-tof-fel",
    "gurke": "Gur-ke",
    "zwiebel": "Zwie-bel",
    "paprika": "Pa-pri-ka",
    "erbse": "Erb-se",
    "bohne": "Boh-ne",
    "linse": "Lin-se",
    "reis": "Reis",
    "nudel": "Nu-del",
    "mehl": "Mehl",
    "zucker": "Zu-cker",
    "salz": "Salz",
    "pfeffer": "Pfef-fer",
    "senf": "Senf",
    "öl": "Öl",
    "essig": "Es-sig",
    "marmelade": "Mar-me-la-de",
    "honig": "Ho-nig",
    "joghurt": "Jo-ghurt",
    "quark": "Quark",
    "sahne": "Sah-ne",
    "pudding": "Pud-ding",
    "keks": "Keks",
    "waffel": "Waf-fel",
    "brezel": "Bre-zel",
    "semmel": "Sem-mel",
    "brötchen": "Bröt-chen",
    "croissant": "Crois-sant",
    "pizza": "Piz-za",
    "pommes": "Pom-mes",
    "hamburger": "Ham-bur-ger",
    "schnitzel": "Schnit-zel",
    "frikadelle": "Fri-ka-del-le",
    "spaghetti": "Spa-ghet-ti",
    "lasagne": "La-sa-gne",
    "salami": "Sa-la-mi",
    "schinken": "Schin-ken",
    "ei": "Ei",
    "eier": "Ei-er",
    "pfannkuchen": "Pfann-ku-chen",
    "müsli": "Müs-li",
    "hafer": "Ha-fer",
    "cornflakes": "Corn-flakes",
    "marmelade": "Mar-me-la-de",
    "nuss": "Nuss",
    "nüsse": "Nüs-se",
    "mandel": "Man-del",
    "rosine": "Ro-si-ne",
    "schokolade": "Scho-ko-la-de",
    "bonbon": "Bon-bon",
    "lutscher": "Lut-scher",
    "kaugummi": "Kau-gum-mi",
    "chips": "Chips",
    "popcorn": "Pop-corn",
    "eiscreme": "Eis-creme",
    "sahne": "Sah-ne",
}

# Extra curated 2–3 syllable first-grade words with splits.
EXTRA = """
O-ma
O-pa
Ma-ma
Pa-pa
La-ma
Mi-mi
O-le
Li-mo
Ho-se
Na-se
Ro-se
To-ma-te
Sa-lat
So-fa
Ha-se
Na-me
No-te
O-fen
Tas-se
Tel-ler
Son-ne
Nu-del
Ho-nig
En-te
I-gel
E-sel
A-me-i-se
A-mei-se
A-na-nas
Me-lo-ne
Ba-na-ne
Su-p-pe
Sup-pe
Ku-chen
Tor-te
Sah-ne
But-ter
Kä-se
Ap-fel
Bir-ne
Kir-sche
Pflau-me
Trau-be
Erd-bee-re
Him-bee-re
Ka-rot-te
Kar-tof-fel
Gur-ke
Zwie-bel
Pa-pri-ka
Erb-se
Boh-ne
Lin-se
Zu-cker
Pfef-fer
Es-sig
Mar-me-la-de
Jo-ghurt
Pud-ding
Waf-fel
Bre-zel
Sem-mel
Bröt-chen
Schin-ken
Ei-er
Müs-li
Ha-fer
Man-del
Ro-si-ne
Lut-scher
Kau-gum-mi
Eis-creme
Hun-de
Kat-ze
Kat-zen
Hun-de
Pfer-de
Kü-he
Scha-fe
Zie-gen
Hüh-ner
Ent-en
Gän-se
Mäu-se
Vö-gel
Fi-sche
Bie-nen
Wes-pen
Hum-meln
Spin-nen
Schmet-ter-lin-ge
Kä-fer
Rau-pen
Schne-cken
Frö-sche
Krö-ten
Ei-dech-sen
Schlan-gen
I-gel
Ha-sen
Ka-nin-chen
Ham-ster
Meer-schwein-chen
Pa-pa-gei
Wel-len-sit-tich
Gold-fisch
Schild-krö-te
Kro-ko-dil
E-le-fant
Gi-raf-fe
Af-fe
Lö-we
Ti-ger
Bär
Pan-da
Pin-gu-in
Del-fin
Wal
Hai
See-hund
Pin-gu-in
Kän-gu-ru
Ze-bra
Ka-mel
Nas-horn
Nil-pferd
Eis-bär
Fuchs
Wolf
Hirsch
Reh
Wild-schwein
Eich-hörn-chen
I-gel
Maul-wurf
Fle-der-maus
Eu-le
U-hu
A-de-bar
Storch
Schwan
En-te
Huhn
Hahn
Kü-ken
Gans
Tau-be
Ra-be
Krä-he
Mei-se
Am-sel
Fink
Spatz
Specht
E-sel
Ma-ul-tier
Po-ny
Foh-len
Kalb
Lamm
Fer-kel
Wel-pe
Kätz-chen
Häs-chen
Mäus-chen
Vö-gel-chen
Fisch-lein
Kind
Kin-der
Ba-by
Jun-ge
Mäd-chen
Ma-ma
Pa-pa
O-ma
O-pa
Tan-te
On-kel
Bru-der
Schwes-ter
Fa-mi-li-e
Freun-din
Freund
Leh-re-rin
Leh-rer
Schu-le
Klas-se
Heft
Stift
Map-pe
Ta-fel
Krei-de
Schwamm
Li-ne-al
Sche-re
Klei-ber
Kleb-stoff
Far-ben
Pin-sel
Pa-pier
Buch
Bü-cher
Ta-sche
Schul-ran-zen
Pau-se
Hof
Turn-hal-le
Sport
Ball
Seil
Rei-fen
Roll-schuh
Fahr-rad
Rol-ler
Schlit-ten
Schi
Schlit-tschuh
Schwimm-bad
Was-ser
Sand
Wie-se
Wald
Baum
Bäu-me
Blatt
Blät-ter
Blu-me
Blu-men
Blü-te
Gras
Strauch
Wur-zel
Ast
Rin-de
Tan-ne
Ei-che
Bu-che
Bir-ke
Lin-de
Kas-ta-nie
Ap-fel-baum
Kirsch-baum
Birn-baum
Pflau-men-baum
Bee-re
Pilz
Moos
Farn
Stein
Fel-sen
Berg
Tal
Fluss
See
Meer
In-sel
Strand
Wel-le
Re-gen
Schnee
Eis
Wind
Wol-ke
Son-ne
Mond
Stern
Him-mel
Re-gen-bo-gen
Ge-wit-ter
Blitz
Don-ner
Ne-bel
Tau
Frost
Hit-ze
Käl-te
Früh-ling
Som-mer
Herbst
Win-ter
Mor-gen
Mit-tag
A-bend
Nacht
Tag
Wo-che
Mo-nat
Jahr
Uhr
Zeit
Stun-de
Mi-nu-te
Haus
Häu-ser
Tür
Tü-ren
Fens-ter
Dach
Wand
Bo-den
De-cke
Trep-pe
Zim-mer
Kü-che
Bad
Flur
Kel-ler
Bo-den
Gar-ten
Hof
Zaun
Tor
Ga-ra-ge
Bal-kon
Kel-ler
Woh-nung
Bett
Kis-sen
De-cke
Schrank
Tisch
Stuhl
So-fa
Lam-pe
Tep-pich
Bild
Spie-gel
Uhr
Re-gal
Schub-la-de
Kühl-schrank
Herd
O-fen
Spü-le
Tel-ler
Tas-se
Glas
Löf-fel
Ga-bel
Mes-ser
Topf
Pfan-ne
Schüs-sel
Ei-mer
Be-sen
Kehr-schau-fel
Lap-pen
Lap-pen
Sei-fe
Hand-tuch
Zahn-bürs-te
Zahn-pas-ta
Kamm
Bürs-te
Spie-gel
Du-sche
Ba-de-wan-ne
Toi-let-te
Klo
Pa-pier
Müll
Ton-ne
Au-to
Bus
Zug
Bahn
Schiff
Boot
Flug-zeug
Ra-ke-te
Fahr-rad
Rol-ler
Mo-tor-rad
Trak-tor
Bag-ger
Kran
Feu-er-wehr
Po-li-zei
Kran-ken-wa-gen
Am-bu-lanz
Stra-ße
Weg
Brü-cke
Am-pel
Schild
Park
Spiel-platz
Ru-sche
Rut-sche
Schau-kel
Wip-pe
Sand-kas-ten
Klet-ter-ge-rüst
Kar-us-sell
Ball
Pup-pe
Ted-dy
Bau-klotz
Le-go
Puz-zle
Spiel
Kar-te
Wür-fel
Brett
Fi-gur
Ku-schel-tier
Luft-bal-lon
Dra-chen
Sei-fen-bla-se
Krei-de
Hüp-fen
Fan-gen
Ver-ste-cken
Fuß-ball
Hand-ball
Ten-nis
Ten-nis
Schwim-men
Tur-nen
Tan-zen
Sin-gen
Ma-len
Bas-teln
Le-sen
Rech-nen
Schrei-ben
Hö-ren
Se-hen
Rie-chen
Schme-cken
Füh-len
La-chen
Wei-nen
Schla-fen
Wa-chen
Es-sen
Trin-ken
Ko-chen
Ba-cken
Wa-schen
Put-zen
Räu-men
Hel-fen
Tei-len
War-ten
Fra-gen
Ant-wor-ten
Sa-gen
Ru-fen
Flüs-tern
Sin-gen
Pfei-fen
Klat-schen
Win-ken
Ni-cken
Lä-cheln
Freu-en
Trös-ten
Um-ar-men
Küs-sen
strei-cheln
Füt-tern
Gie-ßen
Pflan-zen
Ern-ten
Sam-meln
Su-chen
Fin-den
Ver-lie-ren
Ge-win-nen
Zäh-len
Mes-sen
Wie-gen
Bau-en
Kle-ben
Schnei-den
Fal-ten
Rei-ßen
Kni-cken
Ma-len
Kritz-eln
Schrei-ben
Le-sen
Buch-sta-be
Sil-be
Wort
Satz
Ge-schich-te
Mär-chen
Lied
Reim
Vers
Bild
Far-be
Rot
Blau
Gelb
Grün
O-ran-ge
Li-la
Ro-sa
Braun
Schwarz
Weiß
Grau
Bunt
Hell
Dun-kel
Groß
Klein
Dick
Dünn
Lang
Kurz
Hoch
Tief
Breit
Schmal
Rund
E-ckig
Weich
Hart
Warm
Kalt
Heiß
Nass
Tro-cken
Sa-uber
Schmut-zig
Voll
Leer
Schwer
Leicht
Schnell
Lang-sam
Laut
Lei-se
Neu
Alt
Jung
Schön
Lieb
Nett
Froh
Trau-rig
Mü-de
Wach
Hung-rig
Dur-stig
Satt
Krank
Ge-sund
Stark
Schwach
Mu-tig
ängst-lich
Ruh-ig
wild
Brav
Frech
klug
Dumm
Reich
Arm
Re-gen-bo-gen
Mar-me-la-de
Scho-ko-la-de
Fa-mi-li-e
Kin-der-gar-ten
Kin-der-wa-gen
Kin-der-zim-mer
Ba-de-zim-mer
Schlaf-zim-mer
Wohn-zim-mer
Ma-ri-en-kä-fer
Son-nen-blu-me
Was-ser-me-lo-ne
Stra-ßen-bahn
Ei-sen-bahn
Hub-schrau-ber
Bil-der-buch
Mär-chen-buch
Fe-der-map-pe
Groß-mut-ter
Groß-va-ter
Ge-burts-tag
Weih-nach-ten
Os-ter-ha-se
Lö-wen-zahn
Heu-schre-cke
Li-bel-le
See-stern
Schmet-ter-ling
Feu-er-wehr
Ka-me-ra
Kro-ko-dil
A-na-nas
Zi-tro-ne
Pa-pri-ka
Ka-rot-te
Him-bee-re
Erd-bee-re
Leh-re-rin
La-ter-ne
Me-lo-ne
O-ran-ge
Li-ne-al
Fahr-rad
Ei-dech-se
Fle-der-maus
Ka-ri-bu
Va-nil-le
Veil-chen
Schnit-zel
La-sa-gne
Bröt-chen
""".strip().splitlines()


SKIP_KEYS = {
    # 4+ syllables or too long for the 320 px reading layout
    "schmetterlinge",
    "meer-schweinchen",
    "meerschweinchen",
    "wellensittich",
    "schildkröte",
    "wildschwein",
    "eichhörnchen",
    "kastanie",
    "pflaumenbaum",
    "heidelbeere",
    "brombeere",
    "croissant",
    "hamburger",
    "frikadelle",
    "spaghetti",
    "pfannkuchen",
    "cornflakes",
    "krankenwagen",
    "klettergerüst",
    "seifenblase",
    "zahnburste",
    "zahnbürste",
    "zahnpasta",
    "badewanne",
    "toilette",
    "kühlschrank",
    "kehrschaufel",
    "schulranzen",
    "turnhalle",
    "schlittschuh",
    "schwimmbad",
    "spielplatz",
    "sandkasten",
    "karussell",
    "kuscheltier",
    "luftballon",
    "verstecken",
    "antworten",
    "geschichte",
    "buchstabe",
    "ängstlich",
    "schmutzig",
    "aquarium",
    "computer",
    "rhythmus",
    "xylofon",
    "zylinder",
    "kaninchen",
    "kartoffel",
    "richtung",
    "maschine",
    "roboter",
    "telefon",
    "elefant",
    "giraffe",
    "pinguin",
    "känguru",
    "nashorn",
    "nilpferd",
    "eisbär",
    "maultier",
    "klebstoff",
    "polizei",
    "flugzeug",
    "motorrad",
    "krankenwagen",
    "papagei",
    "adebar",
    "eiscreme",
    "kaugummi",
    "lutscher",
    "girlande",
    "radio",
    "kakao",
    "koala",
    "jaguar",
    "oliver",
    "larissa",
    "melanie",
    "tobias",
    "fabian",
    "jakob",
    "julius",
    "niklas",
    "philipp",
    "moritz",
    "esther",
    "hannes",
    "henri",
    "simon",
    "susan",
    "karin",
    "katze",
    "kater",
}


def letters_key(word: str) -> str:
    return word.replace("-", "").replace(" ", "").casefold()


# casefold turns ß into ss, so SPLITS keys must be normalized the same way as lookups.
SPLITS_BY_KEY = {letters_key(k): v for k, v in SPLITS.items()}


def parse_entry(raw: str) -> list[str] | None:
    s = raw.strip()
    if not s or s.startswith("#"):
        return None
    key = letters_key(s)
    mapped = SPLITS_BY_KEY.get(key)
    if mapped:
        if "-" in mapped:
            parts = [p for p in mapped.split("-") if p]
        else:
            parts = [mapped]
    elif "-" in s:
        parts = [p for p in s.split("-") if p]
    else:
        parts = [s]
    if not (1 <= len(parts) <= 4):
        return None
    word = "".join(parts)
    if letters_key(word) in SKIP_KEYS:
        return None
    if len(word) > 14:
        return None
    # Reject leftover bad splits like Su-p-pe
    if any(len(p) == 1 and p.lower() not in "aeiouäöü" and p.lower() not in {"a"} for p in parts[1:]):
        # allow single-vowel syllables such as O-ma, A-me, I-gel
        if not all(p[0].lower() in "aeiouäöü" or len(p) > 1 for p in parts):
            return None
    return parts


def collect() -> list[list[str]]:
    seen = set()
    out = []
    for raw in list(RAW) + list(EXTRA):
        parts = parse_entry(raw)
        if not parts:
            continue
        key = letters_key("".join(parts))
        if key in seen:
            continue
        seen.add(key)
        out.append(parts)
    return out


def c_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def emit(words: list[list[str]]) -> str:
    lines = [
        "#pragma once",
        "#include <stdint.h>",
        "",
        "/*",
        "  Lesespiel-Wortschatz (1- bis 4-silbige deutsche Woerter).",
        "  Silben mit '-' getrennt erzeugen; tools/build_woerter.py schreibt diese Datei.",
        "  Filter im Portal: Schreib-Ufo-Einheiten (SCH/CH/AU/EI/EU zuerst).",
        "",
        "  Neue Woerter:",
        '  - 1 Silbe: { {"Eis", nullptr, nullptr}, 1 },',
        '  - 2 Silben: { {"Sil", "be", nullptr}, 2 },',
        '  - 3 Silben: { {"Sil", "be", "n", nullptr}, 3 },',
        '  - 4 Silben: { {"Re", "gen", "bo", "gen"}, 4 },',
        "*/",
        "",
        "struct Wort {",
        "  const char* s[4];",
        "  uint8_t n;   // 1 bis 4 Silben",
        "};",
        "",
        "const Wort WOERTER[] = {",
    ]
    for parts in words:
        n = len(parts)
        cells = [f'"{c_escape(p)}"' for p in parts]
        while len(cells) < 4:
            cells.append("nullptr")
        lines.append(f"  {{ {{{', '.join(cells)}}}, {n} }},")
    lines.append("};")
    lines.append("")
    lines.append("const int WORT_ANZAHL = sizeof(WOERTER) / sizeof(WOERTER[0]);")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    words = collect()
    text = emit(words)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Wrote {OUT} with {len(words)} words")


if __name__ == "__main__":
    main()
