-- Ventana de frases rapidas: frases hechas ya traducidas que se mandan al chat con un clic.
-- No usa la app externa: las traducciones vienen incluidas, asi funcionan aunque la app este cerrada.

local Api = TraduChat
if not Api then return end

local L = Api.L

-- Orden de las columnas de PHRASES (tras la etiqueta).
local TEXT_LANGS = { "es", "en", "pt", "fr", "de", "it", "ru", "pl", "nl", "tr" }

-- { etiqueta, es, en, pt, fr, de, it, ru, pl, nl, tr }
local PHRASES = {
    { "Hola", "¡Hola!", "Hello!", "Olá!", "Salut !", "Hallo!", "Ciao!", "Привет!", "Cześć!", "Hallo!", "Merhaba!" },
    { "Gracias", "¡Gracias!", "Thanks!", "Obrigado!", "Merci !", "Danke!", "Grazie!", "Спасибо!", "Dzięki!", "Bedankt!", "Teşekkürler!" },
    { "De nada", "¡De nada!", "You're welcome!", "De nada!", "De rien !", "Gern geschehen!", "Prego!", "Пожалуйста!", "Proszę bardzo!", "Graag gedaan!", "Rica ederim!" },
    { "Sí", "Sí", "Yes", "Sim", "Oui", "Ja", "Sì", "Да", "Tak", "Ja", "Evet" },
    { "No", "No", "No", "Não", "Non", "Nein", "No", "Нет", "Nie", "Nee", "Hayır" },
    { "Un momento, por favor", "Un momento, por favor.", "One moment, please.", "Um momento, por favor.", "Un instant, s'il vous plaît.", "Einen Moment, bitte.", "Un attimo, per favore.", "Минутку, пожалуйста.", "Chwileczkę, proszę.", "Een moment, alstublieft.", "Bir saniye lütfen." },
    { "Uso un traductor", "No hablo tu idioma, uso un traductor.", "I don't speak your language, I'm using a translator.", "Não falo a sua língua, estou usando um tradutor.", "Je ne parle pas votre langue, j'utilise un traducteur.", "Ich spreche Ihre Sprache nicht, ich benutze einen Übersetzer.", "Non parlo la tua lingua, uso un traduttore.", "Я не говорю на вашем языке, использую переводчик.", "Nie mówię w twoim języku, używam tłumacza.", "Ik spreek je taal niet, ik gebruik een vertaler.", "Dilinizi konuşamıyorum, çeviri kullanıyorum." },
    { "Frases cortas, por favor", "Escribe frases cortas y simples, por favor.", "Please use short, simple sentences.", "Use frases curtas e simples, por favor.", "Des phrases courtes et simples, s'il vous plaît.", "Bitte kurze, einfache Sätze.", "Frasi brevi e semplici, per favore.", "Пишите короткими простыми фразами, пожалуйста.", "Proszę pisać krótkimi, prostymi zdaniami.", "Korte, simpele zinnen alstublieft.", "Lütfen kısa ve basit cümleler kurun." },
    { "¿Puedo unirme?", "¿Puedo unirme?", "Can I join?", "Posso entrar?", "Je peux me joindre ?", "Kann ich mitkommen?", "Posso unirmi?", "Можно к вам?", "Mogę dołączyć?", "Mag ik meedoen?", "Katılabilir miyim?" },
    { "Busco grupo", "Busco grupo, ¿me invitáis?", "Looking for a group, can you invite me?", "Procuro um grupo, pode me convidar?", "Je cherche un groupe, vous pouvez m'inviter ?", "Ich suche eine Gruppe, könnt ihr mich einladen?", "Cerco un gruppo, mi invitate?", "Ищу группу, пригласите меня?", "Szukam grupy, zaprosicie mnie?", "Ik zoek een groep, kunnen jullie me uitnodigen?", "Grup arıyorum, beni davet eder misiniz?" },
    { "Invítame, por favor", "Invítame, por favor.", "Please invite me.", "Me convide, por favor.", "Invitez-moi, s'il vous plaît.", "Bitte lade mich ein.", "Invitami, per favore.", "Пригласите меня, пожалуйста.", "Zaproś mnie, proszę.", "Nodig me alsjeblieft uit.", "Lütfen beni davet edin." },
    { "¿Qué nivel o gearscore?", "¿Qué nivel o gearscore necesitáis?", "What level or gearscore do you need?", "Que nível ou gearscore vocês precisam?", "Quel niveau ou gearscore il vous faut ?", "Welches Level oder welchen Gearscore braucht ihr?", "Che livello o gearscore vi serve?", "Какой уровень или гирскор нужен?", "Jaki poziom lub gearscore jest potrzebny?", "Welk level of welke gearscore hebben jullie nodig?", "Hangi seviye veya gearscore gerekiyor?" },
    { "Soy tank", "Soy tank.", "I'm a tank.", "Sou tank.", "Je suis tank.", "Ich bin Tank.", "Sono tank.", "Я танк.", "Jestem tankiem.", "Ik ben tank.", "Ben tankım." },
    { "Soy sanador", "Soy sanador.", "I'm a healer.", "Sou healer.", "Je suis healer.", "Ich bin Heiler.", "Sono healer.", "Я хил.", "Jestem healerem.", "Ik ben healer.", "Ben healer'ım." },
    { "Soy DPS", "Soy DPS.", "I'm DPS.", "Sou DPS.", "Je suis DPS.", "Ich bin DPS.", "Sono DPS.", "Я ДПС.", "Jestem DPS-em.", "Ik ben DPS.", "Ben DPS'im." },
    { "Listo", "¡Listo!", "Ready!", "Pronto!", "Prêt !", "Bereit!", "Pronto!", "Готов!", "Gotowy!", "Klaar!", "Hazırım!" },
    { "Estoy AFK un momento", "Estoy AFK un momento.", "AFK for a minute.", "Estou AFK um minuto.", "Je suis AFK une minute.", "Ich bin kurz AFK.", "Sono AFK per un minuto.", "Отойду на минуту.", "Jestem chwilę AFK.", "Ik ben even AFK.", "Bir dakika AFK'yım." },
    { "Perdón, sin querer", "¡Perdón, ha sido sin querer!", "Sorry, my bad!", "Desculpa, foi sem querer!", "Désolé, c'était sans le vouloir !", "Tut mir leid, war keine Absicht!", "Scusa, non l'ho fatto apposta!", "Извини, я не хотел!", "Przepraszam, niechcący!", "Sorry, per ongeluk!", "Pardon, istemeden oldu!" },
    { "Buen trabajo", "¡Buen trabajo, todos!", "Good job, everyone!", "Bom trabalho, pessoal!", "Beau travail, tout le monde !", "Gut gemacht, Leute!", "Bel lavoro, ragazzi!", "Отличная работа, все!", "Dobra robota, wszyscy!", "Goed gedaan, iedereen!", "Herkese iyi iş!" },
    { "Tengo que irme", "Tengo que irme, ¡gracias por el grupo!", "I have to go, thanks for the group!", "Preciso ir, obrigado pelo grupo!", "Je dois y aller, merci pour le groupe !", "Ich muss los, danke für die Gruppe!", "Devo andare, grazie per il gruppo!", "Мне пора, спасибо за группу!", "Muszę iść, dzięki za grupę!", "Ik moet gaan, bedankt voor de groep!", "Gitmem gerek, grup için teşekkürler!" },
    { "¿Cuánto cuesta?", "¿Cuánto cuesta?", "How much is it?", "Quanto custa?", "Combien ça coûte ?", "Wie viel kostet das?", "Quanto costa?", "Сколько это стоит?", "Ile to kosztuje?", "Hoeveel kost het?", "Ne kadar?" },
    { "No me interesa", "No me interesa, gracias.", "Not interested, thanks.", "Não tenho interesse, obrigado.", "Pas intéressé, merci.", "Kein Interesse, danke.", "Non mi interessa, grazie.", "Не интересует, спасибо.", "Nie jestem zainteresowany, dzięki.", "Geen interesse, bedankt.", "İlgilenmiyorum, teşekkürler." },
    { "Ayuda con una misión", "¿Alguien puede ayudarme con una misión?", "Can someone help me with a quest?", "Alguém pode me ajudar com uma missão?", "Quelqu'un peut m'aider avec une quête ?", "Kann mir jemand bei einer Quest helfen?", "Qualcuno può aiutarmi con una missione?", "Кто-нибудь может помочь мне с заданием?", "Czy ktoś pomoże mi z zadaniem?", "Kan iemand me helpen met een quest?", "Biri bana bir görevde yardım edebilir mi?" },
    { "Adiós", "¡Adiós, hasta luego!", "Bye, see you!", "Tchau, até mais!", "Au revoir, à plus !", "Tschüss, bis bald!", "Ciao, a presto!", "Пока, до встречи!", "Cześć, do zobaczenia!", "Doei, tot ziens!", "Güle güle, görüşürüz!" },
}
Api.phraseCount = #PHRASES

-- Packs por situacion, con el mismo formato que PHRASES.
local DUNGEON = {
    { "¿Empezamos?", "¿Listos para empezar?", "Ready to start?", "Prontos para começar?", "Prêts à commencer ?", "Bereit zum Start?", "Pronti a iniziare?", "Готовы начинать?", "Gotowi, zaczynamy?", "Klaar om te beginnen?", "Başlamaya hazır mıyız?" },
    { "Esperad al sanador", "Esperad al sanador, por favor.", "Please wait for the healer.", "Esperem o healer, por favor.", "Attendez le healer, s'il vous plaît.", "Bitte wartet auf den Heiler.", "Aspettate il healer, per favore.", "Подождите хила, пожалуйста.", "Poczekajcie na healera, proszę.", "Wacht op de healer, alsjeblieft.", "Lütfen healer'ı bekleyin." },
    { "Necesito beber", "Necesito beber un momento.", "I need to drink for a moment.", "Preciso beber um momento.", "J'ai besoin de boire un instant.", "Ich muss kurz trinken.", "Devo bere un attimo.", "Мне нужно попить.", "Muszę chwilę się napić.", "Ik moet even drinken.", "Biraz su içmem gerek." },
    { "No tiréis más", "Cuidado, no tiréis de más monstruos.", "Careful, don't pull extra mobs.", "Cuidado, não puxem mais monstros.", "Attention, ne tirez pas d'autres monstres.", "Vorsicht, zieht keine weiteren Monster.", "Attenti, non tirate altri mostri.", "Осторожнее, не тяните лишних мобов.", "Uważajcie, nie ciągnijcie więcej potworów.", "Let op, trek niet meer monsters.", "Dikkat, fazladan canavar çekmeyin." },
    { "Otra vez tras el wipe", "Nos han matado, ¡lo intentamos otra vez!", "We wiped, let's try again!", "Morremos, vamos tentar de novo!", "On a wipe, on réessaie !", "Wipe, wir versuchen es nochmal!", "Wipe, riproviamo!", "Вайп, попробуем ещё раз!", "Wipe, spróbujmy jeszcze raz!", "Wipe, we proberen het opnieuw!", "Wipe oldu, tekrar deneyelim!" },
}

local RAID = {
    { "A sus posiciones", "Todos a sus posiciones, por favor.", "Everyone to your positions, please.", "Todos nas suas posições, por favor.", "Tout le monde à sa position, s'il vous plaît.", "Bitte alle auf ihre Positionen.", "Tutti alle vostre posizioni, per favore.", "Все по местам, пожалуйста.", "Wszyscy na pozycje, proszę.", "Iedereen op zijn plek, alsjeblieft.", "Herkes yerine, lütfen." },
    { "Listo para el jefe", "Estoy listo para el jefe.", "I'm ready for the boss.", "Estou pronto para o chefe.", "Je suis prêt pour le boss.", "Ich bin bereit für den Boss.", "Sono pronto per il boss.", "Я готов к боссу.", "Jestem gotowy na bossa.", "Ik ben klaar voor de boss.", "Boss için hazırım." },
    { "Pausa para buffs", "¿Podemos esperar unos minutos para beber y poner buffs?", "Can we wait a few minutes to drink and buff?", "Podemos esperar uns minutos para beber e buffar?", "On peut attendre quelques minutes pour boire et se buffer ?", "Können wir ein paar Minuten warten, um zu trinken und zu buffen?", "Possiamo aspettare qualche minuto per bere e buffare?", "Можно подождать пару минут, чтобы попить и наложить баффы?", "Możemy poczekać kilka minut, żeby się napić i zbuffować?", "Kunnen we een paar minuten wachten om te drinken en te buffen?", "Su içmek ve buff atmak için birkaç dakika bekleyebilir miyiz?" },
    { "No conozco la estrategia", "No conozco la estrategia, ¿me la explicáis?", "I don't know the fight, can you explain it?", "Não conheço a estratégia, podem explicar?", "Je ne connais pas la stratégie, vous pouvez m'expliquer ?", "Ich kenne die Taktik nicht, könnt ihr sie erklären?", "Non conosco la strategia, me la spiegate?", "Я не знаю тактику, можете объяснить?", "Nie znam taktyki, możecie ją wyjaśnić?", "Ik ken de tactiek niet, kunnen jullie die uitleggen?", "Stratejiyi bilmiyorum, açıklayabilir misiniz?" },
    { "Resucitadme", "¿Me podéis resucitar, por favor?", "Can someone resurrect me, please?", "Podem me ressuscitar, por favor?", "Quelqu'un peut me ressusciter, s'il vous plaît ?", "Kann mich bitte jemand wiederbeleben?", "Qualcuno può resuscitarmi, per favore?", "Воскресите меня, пожалуйста.", "Czy ktoś może mnie wskrzesić, proszę?", "Kan iemand me alsjeblieft doen herleven?", "Biri beni diriltebilir mi, lütfen?" },
    { "Me he desconectado", "Me he desconectado, vuelvo enseguida.", "I got disconnected, back in a moment.", "Caí da conexão, volto já.", "J'ai été déconnecté, je reviens tout de suite.", "Ich wurde getrennt, bin gleich zurück.", "Mi sono disconnesso, torno subito.", "Меня отключило, сейчас вернусь.", "Rozłączyło mnie, zaraz wracam.", "Mijn verbinding viel weg, ik ben zo terug.", "Bağlantım koptu, hemen dönüyorum." },
}

local PVP = {
    { "Defended la base", "¡Defended nuestra base!", "Defend our base!", "Defendam nossa base!", "Défendez notre base !", "Verteidigt unsere Basis!", "Difendete la nostra base!", "Защищайте нашу базу!", "Bronić naszej bazy!", "Verdedig onze basis!", "Üssümüzü savunun!" },
    { "Necesito ayuda aquí", "¡Necesito ayuda aquí!", "I need help here!", "Preciso de ajuda aqui!", "J'ai besoin d'aide ici !", "Ich brauche hier Hilfe!", "Ho bisogno di aiuto qui!", "Мне нужна помощь здесь!", "Potrzebuję tu pomocy!", "Ik heb hier hulp nodig!", "Burada yardıma ihtiyacım var!" },
    { "Vienen enemigos", "¡Vienen enemigos, cuidado!", "Incoming enemies, watch out!", "Inimigos chegando, cuidado!", "Ennemis en approche, attention !", "Gegner im Anmarsch, Vorsicht!", "Nemici in arrivo, attenzione!", "Враги идут, осторожно!", "Wrogowie nadchodzą, uważajcie!", "Vijanden komen eraan, pas op!", "Düşmanlar geliyor, dikkat!" },
    { "Mismo objetivo", "¡Atacad todos al mismo objetivo!", "Everyone attack the same target!", "Todos ataquem o mesmo alvo!", "Tout le monde sur la même cible !", "Alle greifen das gleiche Ziel an!", "Tutti attaccate lo stesso bersaglio!", "Все атакуем одну цель!", "Wszyscy atakujemy ten sam cel!", "Iedereen valt hetzelfde doelwit aan!", "Herkes aynı hedefe saldırsın!" },
    { "Llevo la bandera", "¡Yo llevo la bandera, cubridme!", "I have the flag, cover me!", "Estou com a bandeira, me protejam!", "J'ai le drapeau, couvrez-moi !", "Ich habe die Flagge, gebt mir Deckung!", "Ho la bandiera, copritemi!", "У меня флаг, прикройте!", "Mam flagę, osłaniajcie mnie!", "Ik heb de vlag, dek me!", "Bayrak bende, beni koruyun!" },
    { "Bien jugado", "¡Bien jugado, equipo!", "Well played, team!", "Bem jogado, time!", "Bien joué, l'équipe !", "Gut gespielt, Team!", "Ben giocato, squadra!", "Отлично сыграли, команда!", "Dobra gra, drużyno!", "Goed gespeeld, team!", "İyi oyundu, takım!" },
}

local TRADE = {
    { "Vendo, ofreced precio", "Vendo este objeto, ofreced precio.", "Selling this item, make me an offer.", "Vendo este item, façam uma oferta.", "Je vends cet objet, faites-moi une offre.", "Ich verkaufe diesen Gegenstand, macht mir ein Angebot.", "Vendo questo oggetto, fatemi un'offerta.", "Продаю этот предмет, предлагайте цену.", "Sprzedaję ten przedmiot, składajcie oferty.", "Ik verkoop dit voorwerp, doe een bod.", "Bu eşyayı satıyorum, teklif verin." },
    { "¿Puedes bajar el precio?", "¿Puedes bajar un poco el precio?", "Can you lower the price a bit?", "Pode baixar um pouco o preço?", "Vous pouvez baisser un peu le prix ?", "Kannst du mit dem Preis etwas runtergehen?", "Puoi abbassare un po' il prezzo?", "Можете немного снизить цену?", "Możesz trochę obniżyć cenę?", "Kun je wat van de prijs afdoen?", "Fiyatı biraz indirebilir misin?" },
    { "Trato hecho, compro", "Trato hecho, te lo compro.", "Deal, I'll buy it.", "Fechado, eu compro.", "Marché conclu, je l'achète.", "Abgemacht, ich kaufe es.", "Affare fatto, lo compro.", "Договорились, беру.", "Umowa stoi, kupuję.", "Deal, ik koop het.", "Anlaştık, satın alıyorum." },
    { "Te lo envío por correo", "Te lo envío por correo.", "I'll send it to you by mail.", "Vou te enviar pelo correio.", "Je vous l'envoie par courrier.", "Ich schicke es dir per Post.", "Te lo mando per posta.", "Отправлю вам по почте.", "Wyślę ci to pocztą.", "Ik stuur het je per post.", "Sana postayla göndereceğim." },
    { "Busco artesano", "¿Algún artesano que pueda fabricármelo?", "Is there a crafter who can make this for me?", "Algum artesão pode fabricar isto para mim?", "Y a-t-il un artisan qui pourrait me le fabriquer ?", "Gibt es einen Handwerker, der mir das herstellen kann?", "C'è un artigiano che può costruirmelo?", "Есть ли мастер, который может это сделать?", "Czy jest rzemieślnik, który mi to wykona?", "Is er een ambachtsman die dit voor me kan maken?", "Bunu benim için üretebilecek bir zanaatkâr var mı?" },
    { "Te doy propina", "Te doy propina por el trabajo.", "I'll tip you for the work.", "Dou gorjeta pelo trabalho.", "Je vous laisse un pourboire pour le travail.", "Du bekommst Trinkgeld für die Arbeit.", "Ti lascio una mancia per il lavoro.", "Дам чаевые за работу.", "Dam napiwek za pracę.", "Je krijgt fooi voor het werk.", "İş için bahşiş vereceğim." },
}

local GUILD = {
    { "Buenas a todos", "¡Buenas a todos!", "Hi everyone!", "Olá a todos!", "Salut tout le monde !", "Hallo zusammen!", "Ciao a tutti!", "Всем привет!", "Cześć wszystkim!", "Hallo allemaal!", "Herkese merhaba!" },
    { "¿Alguien para mazmorra?", "¿Alguien quiere hacer una mazmorra?", "Anyone up for a dungeon?", "Alguém quer fazer uma masmorra?", "Quelqu'un veut faire un donjon ?", "Hat jemand Lust auf einen Dungeon?", "Qualcuno ha voglia di fare un dungeon?", "Кто-нибудь хочет пройти подземелье?", "Ktoś chętny na dungeon?", "Iemand zin in een dungeon?", "Dungeon yapmak isteyen var mı?" },
    { "Ayuda con misión de grupo", "¿Alguien me ayuda con una misión de grupo?", "Can anyone help me with a group quest?", "Alguém me ajuda com uma missão de grupo?", "Quelqu'un peut m'aider avec une quête de groupe ?", "Kann mir jemand bei einer Gruppenquest helfen?", "Qualcuno può aiutarmi con una missione di gruppo?", "Кто-нибудь поможет с групповым заданием?", "Czy ktoś pomoże mi z zadaniem grupowym?", "Kan iemand me helpen met een groepsquest?", "Grup görevinde bana yardım edecek biri var mı?" },
    { "Buenas noches", "Me voy a dormir, ¡buenas noches a todos!", "Going to sleep, good night everyone!", "Vou dormir, boa noite a todos!", "Je vais dormir, bonne nuit à tous !", "Ich gehe schlafen, gute Nacht zusammen!", "Vado a dormire, buonanotte a tutti!", "Иду спать, всем спокойной ночи!", "Idę spać, dobranoc wszystkim!", "Ik ga slapen, welterusten allemaal!", "Uyumaya gidiyorum, herkese iyi geceler!" },
    { "Enhorabuena", "¡Enhorabuena!", "Congratulations!", "Parabéns!", "Félicitations !", "Glückwunsch!", "Congratulazioni!", "Поздравляю!", "Gratulacje!", "Gefeliciteerd!", "Tebrikler!" },
}

-- Estos dos packs llevan variables ({zona}, {nombre}, {nivel}) que se rellenan al enviar.
local ZONE = {
    { "¿Alguien en esta zona?", "¿Hay alguien por {zona}?", "Is anyone around {zona}?", "Tem alguém em {zona}?", "Y a-t-il quelqu'un à {zona} ?", "Ist jemand in {zona}?", "C'è qualcuno a {zona}?", "Есть кто-нибудь в {zona}?", "Czy ktoś jest w {zona}?", "Is er iemand in {zona}?", "{zona} bölgesinde kimse var mı?" },
    { "Ayuda con misión aquí", "¿Alguien me ayuda con una misión en {zona}?", "Can anyone help me with a quest in {zona}?", "Alguém me ajuda com uma missão em {zona}?", "Quelqu'un peut m'aider avec une quête à {zona} ?", "Kann mir jemand bei einer Quest in {zona} helfen?", "Qualcuno può aiutarmi con una missione a {zona}?", "Кто-нибудь поможет с заданием в {zona}?", "Czy ktoś pomoże mi z zadaniem w {zona}?", "Kan iemand me helpen met een quest in {zona}?", "{zona} bölgesinde bir görevde bana yardım edecek biri var mı?" },
    { "Compañeros de misiones", "Busco compañeros para hacer misiones en {zona}.", "Looking for people to quest with in {zona}.", "Procuro companheiros para fazer missões em {zona}.", "Je cherche des compagnons pour faire des quêtes à {zona}.", "Ich suche Mitspieler für Quests in {zona}.", "Cerco compagni per fare missioni a {zona}.", "Ищу напарников для заданий в {zona}.", "Szukam towarzyszy do zadań w {zona}.", "Ik zoek mensen om quests mee te doen in {zona}.", "{zona} bölgesinde görev yapacak arkadaşlar arıyorum." },
    { "Me he perdido", "Me he perdido en {zona}, ¿alguien me orienta?", "I'm lost in {zona}, can anyone point me the way?", "Estou perdido em {zona}, alguém me orienta?", "Je suis perdu à {zona}, quelqu'un peut m'indiquer le chemin ?", "Ich habe mich in {zona} verlaufen, kann mir jemand den Weg zeigen?", "Mi sono perso a {zona}, qualcuno mi indica la strada?", "Я заблудился в {zona}, подскажите дорогу?", "Zgubiłem się w {zona}, ktoś wskaże mi drogę?", "Ik ben verdwaald in {zona}, wie wijst me de weg?", "{zona} bölgesinde kayboldum, yolu gösterecek biri var mı?" },
    { "Mazmorra de la zona", "¿Alguien quiere hacer la mazmorra de {zona}?", "Anyone want to run the {zona} dungeon?", "Alguém quer fazer a masmorra de {zona}?", "Quelqu'un veut faire le donjon de {zona} ?", "Hat jemand Lust auf den Dungeon in {zona}?", "Qualcuno vuole fare il dungeon di {zona}?", "Кто-нибудь хочет пройти подземелье в {zona}?", "Ktoś chętny na dungeon w {zona}?", "Iemand zin in de dungeon in {zona}?", "{zona} zindanını yapmak isteyen var mı?" },
}

local INTRO = {
    { "Me presento", "Hola, soy {nombre}, nivel {nivel}.", "Hi, I'm {nombre}, level {nivel}.", "Olá, sou {nombre}, nível {nivel}.", "Salut, je suis {nombre}, niveau {nivel}.", "Hallo, ich bin {nombre}, Level {nivel}.", "Ciao, sono {nombre}, livello {nivel}.", "Привет, я {nombre}, {nivel} уровень.", "Cześć, jestem {nombre}, poziom {nivel}.", "Hallo, ik ben {nombre}, level {nivel}.", "Merhaba, ben {nombre}, seviye {nivel}." },
    { "Hablo español", "Hablo español y un poco de inglés.", "I speak Spanish and a little English.", "Falo espanhol e um pouco de inglês.", "Je parle espagnol et un peu d'anglais.", "Ich spreche Spanisch und ein bisschen Englisch.", "Parlo spagnolo e un po' di inglese.", "Я говорю по-испански и немного по-английски.", "Mówię po hiszpańsku i trochę po angielsku.", "Ik spreek Spaans en een beetje Engels.", "İspanyolca ve biraz İngilizce konuşuyorum." },
    { "Respondo con traductor", "Te respondo con un traductor, puede que tarde un poco.", "I'm answering with a translator, so I may be a bit slow.", "Estou respondendo com um tradutor, posso demorar um pouco.", "Je réponds avec un traducteur, je peux être un peu lent.", "Ich antworte mit einem Übersetzer, es kann etwas dauern.", "Rispondo con un traduttore, potrei essere un po' lento.", "Отвечаю через переводчик, могу немного задерживаться.", "Odpowiadam z pomocą tłumacza, mogę być trochę wolniejszy.", "Ik antwoord met een vertaler, dus ik ben misschien wat traag.", "Çeviri ile cevap veriyorum, biraz geç kalabilirim." },
    { "Soy nuevo por aquí", "Soy nuevo por aquí, ¡un saludo a todos!", "I'm new around here, hello everyone!", "Sou novo por aqui, olá a todos!", "Je suis nouveau ici, salut à tous !", "Ich bin neu hier, hallo zusammen!", "Sono nuovo da queste parti, ciao a tutti!", "Я здесь новенький, всем привет!", "Jestem tu nowy, cześć wszystkim!", "Ik ben nieuw hier, hallo allemaal!", "Buralarda yeniyim, herkese merhaba!" },
    { "Gracias por la paciencia", "Gracias por tu paciencia.", "Thanks for your patience.", "Obrigado pela paciência.", "Merci pour votre patience.", "Danke für deine Geduld.", "Grazie per la pazienza.", "Спасибо за терпение.", "Dzięki za cierpliwość.", "Bedankt voor je geduld.", "Sabrın için teşekkürler." },
}

-- Los packs: id, nombre, frases y alias para /tc f <pack>. "mine" son las frases propias (texto en tu idioma, se traduce al enviar).
local PACKS = {
    { id = "general", title = "General", list = PHRASES, alias = { "general", "g" } },
    { id = "dungeon", title = "Mazmorra", list = DUNGEON, alias = { "dungeon", "mazmorra", "dg" } },
    { id = "raid", title = "Banda", list = RAID, alias = { "raid", "banda" } },
    { id = "pvp", title = "PvP", list = PVP, alias = { "pvp", "bg" } },
    { id = "trade", title = "Comercio", list = TRADE, alias = { "trade", "comercio" } },
    { id = "guild", title = "Hermandad", list = GUILD, alias = { "guild", "hermandad" } },
    { id = "zone", title = "Zona y misiones", list = ZONE, alias = { "zone", "zona", "misiones", "quests" } },
    { id = "intro", title = "Presentación", list = INTRO, alias = { "intro", "presentacion", "presentación" } },
    { id = "mine", title = "Mis frases", alias = { "mine", "mis", "propias" } },
}

local MY_MAX, MY_LEN = 12, 120

local CHATS = {
    { "current", "Chat actual" }, { "say", "Decir" }, { "yell", "Gritar" }, { "party", "Grupo" },
    { "raid", "Banda" }, { "guild", "Hermandad" }, { "instance", "Instancia / BG" },
}

-- El cliente moderno usa INSTANCE_CHAT; el 3.3.5 usa BATTLEGROUND.
local function Destination(kind, editBox)
    if kind == "say" then return { prefix = "/s ", chatType = "SAY" } end
    if kind == "yell" then return { prefix = "/y ", chatType = "YELL" } end
    if kind == "party" then return { prefix = "/p ", chatType = "PARTY" } end
    if kind == "raid" then return { prefix = "/raid ", chatType = "RAID" } end
    if kind == "guild" then return { prefix = "/g ", chatType = "GUILD" } end
    if kind == "instance" then
        if EventRegistry then return { prefix = "/i ", chatType = "INSTANCE_CHAT" } end
        return { prefix = "/bg ", chatType = "BATTLEGROUND" }
    end
    local prefix, chatType, target = Api.ChatDest(editBox)
    return { prefix = prefix, chatType = chatType, target = target }
end

-- Idioma de las frases: el elegido en la ventana o, si no hay, el de /tr.
local function PhraseLang()
    local DB = Api.DB()
    local code = DB.phraseLang ~= "" and DB.phraseLang or DB.out
    for i, known in ipairs(TEXT_LANGS) do
        if known == code then return code, i + 1 end
    end
    return "en", 3
end

local function TextOf(phrase)
    local code, column = PhraseLang()
    return phrase[column], code
end

local function PackOf(name)
    name = tostring(name or ""):lower()
    for _, pack in ipairs(PACKS) do
        if pack.id == name then return pack end
        for _, alias in ipairs(pack.alias) do
            if alias == name then return pack end
        end
    end
end

local function CurrentPack()
    return PackOf(Api.DB().phrasePack) or PACKS[1]
end

-- Las frases propias son texto tuyo (sin columnas): se traducen al enviarlas.
-- Una frase hecha que has reescrito ("original" guarda la de fabrica) se trata igual que una propia.
local function Items(pack)
    local DB = Api.DB()
    if not pack.list then
        local items = {}
        for i, text in ipairs(DB.myPhrases or {}) do items[i] = { custom = text } end
        return items
    end
    local edits = DB.phraseEdits
    if type(edits) ~= "table" or next(edits) == nil then return pack.list end
    local items = {}
    for i, phrase in ipairs(pack.list) do
        local text = edits[pack.id .. "/" .. phrase[1]]
        items[i] = type(text) == "string" and { custom = text, original = phrase } or phrase
    end
    return items
end

-- Columna de la frase hecha en el idioma en el que lees (el espanol si no la hay): es el texto que se edita.
local function OwnColumn()
    local mine = (Api.DB().lang or "es"):match("^[^%-]+")
    for i, known in ipairs(TEXT_LANGS) do
        if known == mine then return i + 1 end
    end
    return 2
end

-- Recorta por caracteres, sin partir una letra de varios bytes.
local function Short(text, max)
    local out, count = {}, 0
    for ch in text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
        count = count + 1
        if count > max then return table.concat(out) .. "..." end
        out[count] = ch
    end
    return text
end

local function LabelOf(phrase)
    return phrase.custom and Short(phrase.custom, 34) or L(phrase[1])
end

-- Etiqueta corta para los botones de la barra: palabras enteras sin signos de apertura (¡ ¿), midiendo el ancho real.
local BAR_CHARS, BAR_PAD = 10, 16

local function CharCount(text)
    local _, count = text:gsub("[%z\1-\127\194-\244]", "")
    return count
end

local function Fits(button, text, width)
    local fs = button.GetFontString and button:GetFontString()
    if type(fs) == "table" and fs.GetStringWidth then
        button:SetText(text)
        local w = fs:GetStringWidth()
        if type(w) == "number" and w > 0 then return w <= width - BAR_PAD end
    end
    return CharCount(text) <= BAR_CHARS
end

local function BarLabel(button, phrase, width)
    local text = LabelOf(phrase):gsub("%.%.%.$", ""):gsub("¡", ""):gsub("¿", "")
    local label
    for word in text:gmatch("%S+") do
        word = word:gsub("[!?%.,;:]+$", "")
        if word ~= "" then
            local try = label and (label .. " " .. word) or word
            if not Fits(button, try, width) then
                if label then break end
                local n = CharCount(word)
                repeat
                    n = n - 1
                    try = Short(word, n):gsub("%.%.%.$", "") .. "."
                until n <= 1 or Fits(button, try, width)
                return try
            end
            label = try
        end
    end
    return label or ""
end

function Api.PhraseText(index, packId)
    local pack = packId and PackOf(packId) or PACKS[1]
    local phrase = pack and Api.DB() and Items(pack)[index]
    if not phrase or phrase.custom then return nil end
    return TextOf(phrase)
end

-- Una frase hecha por su etiqueta y en el idioma pedido (en, si ese pack no la trae en el suyo).
function Api.PhraseIn(label, code)
    local column = 3
    for i, known in ipairs(TEXT_LANGS) do
        if known == code then column = i + 1 end
    end
    for _, pack in ipairs(PACKS) do
        for _, phrase in ipairs(pack.list or {}) do
            if phrase[1] == label then return phrase[column] or phrase[3] end
        end
    end
end

-- Saludo para quien escribe en otro idioma: "¡Hola!" y que usas un traductor, ya en su idioma.
function Api.Greeting(code)
    local hello, note = Api.PhraseIn("Hola", code), Api.PhraseIn("Uso un traductor", code)
    if not hello then return nil end
    return note and (hello .. " " .. note) or hello
end

local function CleanPhrase(text)
    text = tostring(text or ""):gsub("|", ""):match("^%s*(.-)%s*$")
    if text == "" or #text > MY_LEN then return nil, L("la frase debe tener entre 1 y 120 caracteres") end
    return text
end

function Api.AddPhrase(text)
    local DB = Api.DB()
    if not DB then return false end
    local why
    text, why = CleanPhrase(text)
    if not text then return false, why end
    DB.myPhrases = DB.myPhrases or {}
    for _, known in ipairs(DB.myPhrases) do
        if known == text then return false, L("ya tienes esa frase") end
    end
    if #DB.myPhrases >= MY_MAX then return false, L("ya tienes demasiadas frases propias (máximo 12)") end
    DB.myPhrases[#DB.myPhrases + 1] = text
    return true, text
end

function Api.RemovePhrase(index)
    local DB = Api.DB()
    index = tonumber(index)
    if not (DB and index and DB.myPhrases and DB.myPhrases[index]) then return false end
    table.remove(DB.myPhrases, index)
    return true
end

-- Cambia el texto de la frase `index` de un pack: en "Mis frases" la sustituye; en un pack hecho guarda tu version
-- (si escribes la de fabrica, la edicion desaparece y vuelve la traducida de serie).
function Api.EditPhrase(packId, index, text)
    local DB = Api.DB()
    local pack = DB and PackOf(packId)
    index = tonumber(index)
    index = index and math.floor(index)
    local phrase = pack and index and Items(pack)[index]
    if not phrase then return false, L("no hay una frase con ese número en ese pack") end
    local why
    text, why = CleanPhrase(text)
    if not text then return false, why end
    if not pack.list then
        for i, known in ipairs(DB.myPhrases) do
            if i ~= index and known == text then return false, L("ya tienes esa frase") end
        end
        DB.myPhrases[index] = text
        return true, text
    end
    local original = phrase.original or phrase
    DB.phraseEdits = DB.phraseEdits or {}
    DB.phraseEdits[pack.id .. "/" .. original[1]] = text ~= original[OwnColumn()] and text or nil
    return true, text
end

-- Devuelve una frase hecha editada a su texto de fabrica.
function Api.RestorePhrase(packId, index)
    local DB = Api.DB()
    local pack = DB and PackOf(packId)
    index = tonumber(index)
    index = index and math.floor(index)
    local phrase = pack and pack.list and index and Items(pack)[index]
    if not (phrase and phrase.original) then return false end
    DB.phraseEdits[pack.id .. "/" .. phrase.original[1]] = nil
    return true
end

local frame, bar
-- Modo edicion de la ventana (no se guarda) y la frase que se esta cambiando ({ pack, index }).
local editing, target = false, nil

local function ClearTarget()
    target = nil
    if frame then
        frame.addBox:SetText("")
        frame.addBox:ClearFocus()
    end
end

local function LangChoices()
    local DB = Api.DB()
    local list = { { "", L("Igual que /tr") .. " (" .. L(Api.LangName(DB.out)) .. ")", true } }
    for _, code in ipairs(TEXT_LANGS) do list[#list + 1] = { code, L(Api.LangName(code)), true } end
    return list
end

local function PackChoices()
    local list = {}
    for _, pack in ipairs(PACKS) do list[#list + 1] = { pack.id, pack.title } end
    return list
end

local function BarRefresh()
    if not bar then return end
    local pack = CurrentPack()
    bar.packButton:SetText(L(pack.title))
    local items = Items(pack)
    for i, b in ipairs(bar.buttons) do
        local phrase = items[i]
        b.phrase = phrase
        -- un hueco libre queda visible pero apagado, para que la barra no cambie de forma
        b:SetText(phrase and BarLabel(b, phrase, tonumber(b:GetWidth()) or 76) or "")
        b:SetAlpha(phrase and 1 or 0.35)
        if phrase then b:Enable() else b:Disable() end
        b:Show()
    end
end

-- Texto buscado en la ventana (en minusculas); filtra las frases que se ven.
local query = ""

local function Matches(phrase)
    if query == "" then return true end
    local _, column = PhraseLang()
    local hay = table.concat({ LabelOf(phrase), phrase.custom or "", phrase[2] or "", phrase[column] or "" }, " ")
    return hay:lower():find(query, 1, true) ~= nil
end

local function Refresh()
    BarRefresh()
    if not frame or not Api.DB() then return end
    local code = PhraseLang()
    local DB = Api.DB()
    local langName = L(Api.LangName(code))
    frame.langButton:SetText(L("Idioma: ") .. (DB.phraseLang == "" and (langName .. " (/tr)") or langName))
    local chat = CHATS[1][2]
    for _, c in ipairs(CHATS) do if c[1] == DB.phraseChat then chat = c[2] end end
    frame.chatButton:SetText(L("Enviar a: ") .. L(chat))
    local pack = CurrentPack()
    frame.packButton:SetText(L("Pack: ") .. L(pack.title))
    frame.barButton:SetChecked(DB.bar and DB.bar.on and true or false)
    frame.editButton:SetChecked(editing)
    local items = Items(pack)
    if target and (target.pack ~= pack.id or not items[target.index]) then ClearTarget() end
    local slots = {}
    for i, phrase in ipairs(items) do
        if Matches(phrase) then slots[#slots + 1] = i end
    end
    for k, b in ipairs(frame.buttons) do
        local i = slots[k]
        b.index = i
        b.phrase = i and items[i]
        if i then
            local label = LabelOf(items[i])
            b:SetText((target and target.index == i) and (">> " .. label) or label)
            b:Show()
        else
            b:Hide()
        end
    end
    local mine = pack.id == "mine"
    local editor = mine or (editing and target ~= nil)
    if editor then
        frame.addBox:Show()
        frame.addButton:Show()
    else
        frame.addBox:Hide()
        frame.addButton:Hide()
    end
    local chosen = target and items[target.index]
    frame.addButton:SetText(L(target and "Guardar" or "Añadir"))
    if chosen then
        if chosen.original or chosen.custom then
            frame.removeButton:SetText(L(chosen.original and "Restaurar" or "Borrar"))
            frame.removeButton:Show()
        else
            frame.removeButton:Hide()
        end
        frame.cancelButton:Show()
    else
        frame.removeButton:Hide()
        frame.cancelButton:Hide()
    end
    frame:SetHeight(editor and 490 or 424)
    frame.hint:SetText(editing and L("Modo edición: pulsa una frase para cambiarla (no se envía).")
        or L("Clic: enviar · Clic derecho: dejar en la caja del chat"))
    local empty = ""
    if mine and #items == 0 then
        empty = L("Aún no tienes frases propias. Escribe una abajo (en tu idioma) y púlsa Añadir.")
    elseif #slots == 0 and #items > 0 then
        empty = L("Ninguna frase coincide con la búsqueda.")
    end
    frame.emptyText:SetText(empty)
end

-- Carga una frase de la ventana en la caja de abajo para cambiarla.
local function SelectTarget(index)
    local pack = CurrentPack()
    local phrase = Items(pack)[index]
    if not phrase then return end
    target = { pack = pack.id, index = index }
    frame.addBox:SetText(phrase.custom or phrase[OwnColumn()] or phrase[2] or "")
    Refresh()
    if frame.addBox.SetFocus then frame.addBox:SetFocus() end
end

local function SetEditing(on)
    editing = on and true or false
    ClearTarget()
    Refresh()
end

local function Send(phrase, button, editBox)
    local DB = Api.DB()
    local dest = Destination(DB.phraseChat, editBox)
    if phrase.custom then
        local code = DB.phraseLang ~= "" and DB.phraseLang or DB.out
        local mine = (DB.lang or "es"):match("^[^%-]+")
        if code == mine then
            if button == "RightButton" then Api.ToChatBox(phrase.custom, dest) else Api.SendText(phrase.custom, dest) end
        elseif button == "RightButton" then
            Api.ToChatBox("/tc " .. code .. " " .. phrase.custom, { prefix = "" })
        else
            Api.TranslateAndSend(phrase.custom, code, dest)
        end
        return
    end
    local text = TextOf(phrase)
    if not text then return end
    if button == "RightButton" then
        Api.ToChatBox(text, dest)
    else
        Api.SendText(text, dest)
    end
end

local function ShowTip(self)
    local phrase = self.phrase
    if not phrase then return end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    if phrase.original then
        GameTooltip:SetText(phrase.custom, 1, 1, 1, 1, true)
        GameTooltip:AddLine(L("Original: ") .. phrase.original[OwnColumn()], 0.7, 0.7, 0.7, true)
        GameTooltip:AddLine(L("Frase editada por ti: se traduce con la app al enviarla. Clic izquierdo: enviar. Clic derecho: dejar en la caja del chat."), 0.5, 0.8, 1, true)
    elseif phrase.custom then
        GameTooltip:SetText(phrase.custom, 1, 1, 1, 1, true)
        GameTooltip:AddLine(L("Frase propia: se traduce con la app al enviarla. Clic izquierdo: enviar. Clic derecho: dejar en la caja del chat. Mayús+clic en la ventana: borrar."), 0.5, 0.8, 1, true)
    else
        local text, code = TextOf(phrase)
        GameTooltip:SetText(Api.Expand and Api.Expand(text or "") or text or "", 1, 1, 1, 1, true)
        if code ~= "es" then GameTooltip:AddLine(phrase[2], 0.7, 0.7, 0.7, true) end
        GameTooltip:AddLine(L("Clic izquierdo: enviar. Clic derecho: dejar en la caja del chat."), 0.5, 0.8, 1, true)
    end
    if self.onBar and Api.Look.Opt("confirmBar") then
        GameTooltip:AddLine(L("Mayús+clic: enviar. Sin Mayús, la frase solo queda en la caja del chat."), 1, 0.69, 0, true)
    end
    GameTooltip:Show()
end

local function SelectPack(pack)
    Api.DB().phrasePack = pack.id
    ClearTarget()
    Refresh()
end

-- Elige el pack de la ventana y de la barra (lo usa el panel de opciones).
function Api.SetPhrasePack(id)
    local pack = PackOf(id)
    if not (pack and Api.DB()) then return false end
    SelectPack(pack)
    return true
end

--------------------------------------------------------------------------- barra junto al chat

local BAR_SLOTS, BAR_COLS, BAR_W, BAR_H, BAR_TOP = 10, 5, 76, 18, 22

-- Con "Confirmar con Mayús" (Aspecto y ventanas) un clic suelto solo deja la frase en la caja del chat.
local function BarClick(self, button)
    if not self.phrase then return end
    if Api.Look.Opt("confirmBar") and not IsShiftKeyDown() then button = "RightButton" end
    Send(self.phrase, button)
end

local function SmallFonts(button)
    if button.SetNormalFontObject and GameFontNormalSmall then button:SetNormalFontObject(GameFontNormalSmall) end
    if button.SetHighlightFontObject and GameFontHighlightSmall then button:SetHighlightFontObject(GameFontHighlightSmall) end
    if button.SetDisabledFontObject and GameFontDisableSmall then button:SetDisabledFontObject(GameFontDisableSmall) end
end

local function PlaceBar()
    local DB = Api.DB()
    bar:ClearAllPoints()
    if DB.bar.x and DB.bar.y then
        bar:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", DB.bar.x, DB.bar.y)
    elseif ChatFrame1 then
        bar:SetPoint("BOTTOMLEFT", ChatFrame1, "TOPLEFT", 0, 60)
    else
        bar:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 30, 280)
    end
end

-- "Restablecer posiciones": la barra vuelve a ir encima del chat.
Api.Win.OnReset(function()
    local DB = Api.DB()
    if DB and DB.bar then DB.bar.x, DB.bar.y = nil, nil end
    if bar then PlaceBar() end
end)

local function BuildBar()
    local DB = Api.DB()
    bar = CreateFrame("Frame", "TraduChatBar", UIParent)
    bar:SetWidth(BAR_COLS * BAR_W)
    bar:SetHeight(BAR_TOP + 2 * BAR_H)
    bar:SetFrameStrata("MEDIUM")
    bar:SetMovable(true)
    bar:SetClampedToScreen(true)
    PlaceBar()

    local pack = CreateFrame("Button", nil, bar, "UIPanelButtonTemplate")
    pack:SetWidth(120)
    pack:SetHeight(20)
    pack:SetPoint("TOPLEFT", bar, "TOPLEFT", 0, 0)
    pack:RegisterForDrag("LeftButton")
    Api.MakeDropdown(pack, function() return PackChoices(), CurrentPack().id end, function(id)
        local chosen = PackOf(id)
        if chosen then SelectPack(chosen) end
    end)
    pack:SetScript("OnDragStart", function() bar:StartMoving() end)
    pack:SetScript("OnDragStop", function()
        bar:StopMovingOrSizing()
        local x, y = bar:GetLeft(), bar:GetBottom()
        if x and y then DB.bar.x, DB.bar.y = x, y end
    end)
    pack:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText(L("Frases rápidas"), 1, 1, 1)
        GameTooltip:AddLine(L("Clic: elegir el pack de frases. Arrastra para mover la barra."), 0.5, 0.8, 1, true)
        GameTooltip:Show()
    end)
    pack:SetScript("OnLeave", function() GameTooltip:Hide() end)
    bar.packButton = pack

    local more = CreateFrame("Button", nil, bar, "UIPanelButtonTemplate")
    more:SetWidth(24)
    more:SetHeight(20)
    more:SetPoint("LEFT", pack, "RIGHT", 0, 0)
    more:SetText("...")
    more:SetScript("OnClick", function() Api.OpenPhrases() end)
    more:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText(L("Todas las frases"), 1, 1, 1)
        GameTooltip:Show()
    end)
    more:SetScript("OnLeave", function() GameTooltip:Hide() end)

    local mini = CreateFrame("Button", nil, bar, "UIPanelButtonTemplate")
    mini:SetWidth(44)
    mini:SetHeight(20)
    mini:SetPoint("LEFT", more, "RIGHT", 0, 0)
    mini:SetText("Mini")
    mini:SetScript("OnClick", function() if Api.MiniCommand then Api.MiniCommand("") end end)
    mini:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText(L("Mini chat bilingüe"), 1, 1, 1)
        GameTooltip:AddLine(L("Clic: abrir o cerrar la ventana con los últimos mensajes traducidos."), 0.5, 0.8, 1, true)
        GameTooltip:Show()
    end)
    mini:SetScript("OnLeave", function() GameTooltip:Hide() end)
    bar.miniButton = mini

    bar.buttons = {}
    for i = 1, BAR_SLOTS do
        local col, row = (i - 1) % BAR_COLS, math.floor((i - 1) / BAR_COLS)
        local b = CreateFrame("Button", nil, bar, "UIPanelButtonTemplate")
        b:SetWidth(BAR_W)
        b:SetHeight(BAR_H)
        b:SetPoint("TOPLEFT", bar, "TOPLEFT", col * BAR_W, -(BAR_TOP + row * BAR_H))
        SmallFonts(b)
        b.onBar = true
        b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
        b:SetScript("OnClick", BarClick)
        b:SetScript("OnEnter", ShowTip)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        bar.buttons[i] = b
    end
end

function Api.PhraseBarOn()
    local DB = Api.DB()
    return DB ~= nil and DB.bar ~= nil and DB.bar.on == true
end

function Api.SetPhraseBar(on)
    local DB = Api.DB()
    if not DB then return end
    DB.bar.on = on and true or false
    if DB.bar.on then
        if not bar then BuildBar() end
        BarRefresh()
        bar:Show()
    elseif bar then
        bar:Hide()
    end
    Refresh()
end

function Api.InitPhrases()
    if Api.PhraseBarOn() then Api.SetPhraseBar(true) end
end

local function ListPack(pack)
    local code = PhraseLang()
    Api.Print(("%s (%d):"):format(L(pack.title), #Items(pack)))
    for i, phrase in ipairs(Items(pack)) do
        if phrase.custom then
            Api.Print(("%d. %s"):format(i, phrase.custom))
        else
            Api.Print(("%d. %s: %s"):format(i, L(phrase[1]), TextOf(phrase) or ""))
        end
    end
    Api.Print(L("Envía con /tc f <número> (o /tc f <pack> <número>). Packs: general, mazmorra, banda, pvp, comercio, hermandad, mis. Idioma: ") .. code)
end

-- /tc f ...: abre la ventana, lista un pack, envia la frase n o gestiona las frases propias.
function Api.PhraseCommand(rest, editBox)
    local DB = Api.DB()
    if not DB then return end
    rest = tostring(rest or ""):match("^%s*(.-)%s*$")
    if rest == "" then Api.OpenPhrases(); return end
    local verb, tail = rest:match("^(%S+)%s*(.-)$")
    verb = verb:lower()
    if verb == "add" or verb == "añadir" or verb == "anadir" then
        local ok, result = Api.AddPhrase(tail)
        Api.Print(ok and (L("añadida a «Mis frases»: ") .. result) or result)
        Refresh()
    elseif verb == "del" or verb == "borrar" or verb == "quitar" then
        if Api.RemovePhrase(tail) then
            Api.Print(L("frase propia borrada"))
            Refresh()
        else
            Api.Print(L("no tienes una frase propia con ese número (/tc f mis)"))
        end
    elseif verb == "edit" or verb == "editar" then
        local number, text = tail:match("^(%d+)%s*(.-)$")
        if not number then
            Api.Print(L("uso: /tc f edit <número> <texto>  (cambia esa frase del pack actual; ver /tc f lista)"))
            return
        end
        local ok, result = Api.EditPhrase(CurrentPack().id, number, text)
        Api.Print(ok and (L("frase cambiada: ") .. result) or result)
        Refresh()
    elseif verb == "reset" or verb == "restaurar" then
        if Api.RestorePhrase(CurrentPack().id, tail) then
            Api.Print(L("frase restaurada a la de fábrica"))
            Refresh()
        else
            Api.Print(L("esa frase no está editada (/tc f lista)"))
        end
    elseif verb == "lista" or verb == "list" then
        ListPack(CurrentPack())
    else
        local number = tonumber(verb)
        local pack = CurrentPack()
        if not number then
            pack = PackOf(verb)
            if not pack then
                Api.Print(L("uso: /tc f | /tc f <pack> | /tc f <número> | /tc f <pack> <número> | add <texto> | del <número> | edit <número> <texto> | reset <número>"))
                return
            end
            number = tonumber(tail)
            if not number then
                SelectPack(pack)
                ListPack(pack)
                return
            end
        end
        local phrase = Items(pack)[math.floor(number)]
        if not phrase then
            Api.Print((L("no hay una frase %d en «%s» (/tc f lista)")):format(number, L(pack.title)))
            return
        end
        Send(phrase, "LeftButton", editBox)
    end
end

local function Build()
    frame = Api.Win.Create({ name = "TraduChatPhrases", title = L("Frases rápidas"), width = 540, height = 424 })
    local hint = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    hint:SetPoint("TOPLEFT", frame, "TOPLEFT", 16, -36)
    hint:SetText(L("Clic: enviar · Clic derecho: dejar en la caja del chat"))

    local function Selector(x, y, source, pick)
        local b = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
        b:SetWidth(172)
        b:SetHeight(22)
        b:SetPoint("TOPLEFT", frame, "TOPLEFT", x, y)
        Api.MakeDropdown(b, source, pick)
        return b
    end
    -- Interruptor: casilla con su texto (el texto tambien es clicable).
    local function Switch(x, y, text, onClick)
        local box = CreateFrame("CheckButton", nil, frame, "UICheckButtonTemplate")
        box:SetWidth(24)
        box:SetHeight(24)
        box:SetPoint("TOPLEFT", frame, "TOPLEFT", x, y)
        local label = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", box, "RIGHT", 0, 1)
        label:SetText(L(text))
        box.label = label
        if box.SetHitRectInsets then box:SetHitRectInsets(0, -(label:GetStringWidth() or 0) - 4, 0, 0) end
        box:SetScript("OnClick", function(self) onClick(self:GetChecked() and true or false) end)
        return box
    end
    frame.langButton = Selector(12, -52, function() return LangChoices(), Api.DB().phraseLang end, function(code)
        Api.DB().phraseLang = code
        Refresh()
    end)
    frame.chatButton = Selector(188, -52, function()
        local kinds = {}
        for _, c in ipairs(CHATS) do kinds[#kinds + 1] = { c[1], c[2] } end
        return kinds, Api.DB().phraseChat
    end, function(kind)
        Api.DB().phraseChat = kind
        Refresh()
    end)
    frame.packButton = Selector(364, -52, function() return PackChoices(), CurrentPack().id end, function(id)
        local chosen = PackOf(id)
        if chosen then SelectPack(chosen) end
    end)
    frame.barButton = Switch(12, -80, "Barra junto al chat", function(on) Api.SetPhraseBar(on) end)
    frame.editButton = Switch(182, -80, "Editar frases", function(on) SetEditing(on) end)
    frame.editButton:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(L("Editar frases"), 1, 1, 1)
        GameTooltip:AddLine(L("Actívalo y pulsa una frase para cambiar su texto, también las que vienen de serie. Escríbela en tu idioma: se traduce con la app al enviarla. Puedes usar {zona}, {objetivo}, {nombre}, {nivel} y {clase}."), 0.5, 0.8, 1, true)
        GameTooltip:Show()
    end)
    frame.editButton:SetScript("OnLeave", function() GameTooltip:Hide() end)
    frame.hint = hint

    local searchLabel = frame:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
    searchLabel:SetPoint("TOPLEFT", frame, "TOPLEFT", 330, -87)
    searchLabel:SetText(L("Buscar:"))
    frame.search = CreateFrame("EditBox", nil, frame, "InputBoxTemplate")
    frame.search:SetWidth(130)
    frame.search:SetHeight(20)
    frame.search:SetPoint("TOPLEFT", frame, "TOPLEFT", 392, -83)
    frame.search:SetAutoFocus(false)
    frame.search:SetMaxLetters(40)
    frame.search:SetScript("OnTextChanged", function(self)
        local text = (self:GetText() or ""):lower():match("^%s*(.-)%s*$")
        if text == query then return end
        query = text
        Refresh()
    end)
    frame.search:SetScript("OnEscapePressed", function(self)
        self:SetText("")
        self:ClearFocus()
    end)
    frame.search:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)

    frame.buttons = {}
    for i = 1, #PHRASES do
        local col, row = (i - 1) % 2, math.floor((i - 1) / 2)
        local b = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
        b:SetWidth(258)
        b:SetHeight(22)
        b:SetPoint("TOPLEFT", frame, "TOPLEFT", 12 + col * 262, -112 - row * 24)
        b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
        b:SetScript("OnClick", function(self, button)
            local phrase, index = self.phrase, self.index
            if not (phrase and index) then return end
            if editing then
                SelectTarget(index)
            elseif phrase.custom and not phrase.original and IsShiftKeyDown() then
                Api.RemovePhrase(index)
                Refresh()
            else
                Send(phrase, button)
            end
        end)
        b:SetScript("OnEnter", ShowTip)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        frame.buttons[i] = b
    end

    frame.emptyText = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    frame.emptyText:SetPoint("TOPLEFT", frame, "TOPLEFT", 16, -120)

    frame.addBox = CreateFrame("EditBox", nil, frame, "InputBoxTemplate")
    frame.addBox:SetWidth(500)
    frame.addBox:SetHeight(22)
    frame.addBox:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 20, 44)
    frame.addBox:SetAutoFocus(false)
    frame.addBox:SetMaxLetters(MY_LEN)
    local function Commit()
        local text = frame.addBox:GetText()
        if target then
            local ok, result = Api.EditPhrase(target.pack, target.index, text)
            if ok then ClearTarget() else Api.Print(result) end
        else
            local ok, result = Api.AddPhrase(text)
            if ok then frame.addBox:SetText("") else Api.Print(result) end
        end
        frame.addBox:ClearFocus()
        Refresh()
    end
    frame.addBox:SetScript("OnEnterPressed", Commit)
    frame.addBox:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)

    local function EditorButton(anchor, width, text, onClick)
        local b = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
        b:SetWidth(width)
        b:SetHeight(22)
        if anchor then b:SetPoint("LEFT", anchor, "RIGHT", 8, 0) else b:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 20, 14) end
        b:SetText(L(text))
        b:SetScript("OnClick", onClick)
        return b
    end
    frame.addButton = EditorButton(nil, 110, "Añadir", Commit)
    frame.removeButton = EditorButton(frame.addButton, 110, "Restaurar", function()
        if not target then return end
        if target.pack == "mine" then Api.RemovePhrase(target.index) else Api.RestorePhrase(target.pack, target.index) end
        ClearTarget()
        Refresh()
    end)
    frame.cancelButton = EditorButton(frame.removeButton, 110, "Cancelar", function()
        ClearTarget()
        Refresh()
    end)

    frame:SetScript("OnShow", Refresh)
end

function Api.OpenPhrases()
    if not Api.DB() then return end
    if not frame then Build() end
    Api.Win.Toggle(frame)
end
