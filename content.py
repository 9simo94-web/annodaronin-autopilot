"""Topics, hashtags and Gemini prompts for Anno da Ronin (Italian)."""

TOPICS = [
    # disciplina
    "svegliarsi presto senza odiarlo", "la regola dei 2 minuti per iniziare", "disciplina vs motivazione",
    "fare le cose quando non ne hai voglia", "la promessa a te stesso", "il potere del 1% al giorno",
    "smettere di procrastinare oggi", "la routine del mattino del ronin", "la routine della sera",
    "dire no alle distrazioni", "il telefono come ladro di tempo", "allenarsi anche quando piove",
    "la solitudine come allenamento", "finire quello che inizi", "costanza piu forte del talento",
    "il dolore della disciplina vs il dolore del rimpianto", "tenere un diario ogni giorno",
    "la dopamina facile e come liberarsene", "il silenzio come arma", "fare un passo alla volta",
    # abitudini
    "come costruire un'abitudine in 30 giorni", "abitudini piccole, risultati enormi",
    "eliminare una cattiva abitudine", "l'ambiente decide piu della forza di volonta",
    "dormire bene per vincere la giornata", "leggere 10 pagine al giorno", "camminare 30 minuti al giorno",
    "bere acqua e alimentarsi con disciplina", "non rompere la catena", "le abitudini dei vincitori silenziosi",
    # soldi / mentalita finanziaria
    "pagare prima te stesso", "il fondo di emergenza", "spese invisibili che ti rubano i soldi",
    "l'interesse composto spiegato semplice", "la regola delle 48 ore prima di comprare",
    "vivere sotto le proprie possibilita", "uscire dai debiti un passo alla volta",
    "investire in te stesso prima di tutto", "imparare una competenza che paga", "il budget 50/30/20",
    "smettere di comprare per sentirsi meglio", "risparmiare anche con poco", "lo status che ti rende povero",
    "mentalita da costruttore vs mentalita da consumatore", "guadagnare tempo prima che soldi",
    # mentalita
    "non aspettare il momento perfetto", "il confronto con gli altri ti distrugge", "controlla solo cio che puoi",
    "fallire e ricominciare", "parlare meno, fare di piu", "stare lontano da chi ti abbassa",
    "la paura come bussola", "l'ego che ti blocca", "sii paziente con i risultati, impaziente con le azioni",
    "il guerriero che lavora in silenzio", "la calma sotto pressione", "uscire dalla zona di comfort",
    "la gratitudine del guerriero", "gestire la rabbia come un samurai", "ricominciare da zero a 30 anni",
]

HASHTAGS_CORE = ["#disciplina", "#crescitapersonale", "#mentalita", "#abitudini", "#motivazione"]
HASHTAGS_POOL = [
    "#samurai", "#ronin", "#educazionefinanziaria", "#mentalitavincente", "#sviluppopersonale",
    "#motivazioneitaliana", "#crescitamentale", "#autodisciplina", "#bushido", "#stoicismo",
    "#produttivita", "#obiettivi", "#mindset", "#risparmiare", "#libertafinanziaria",
    "#frasimotivazionali", "#citazioni", "#forzadivolonta", "#routine", "#migliorarsi",
]

CAROUSEL_PROMPT = """Sei l'autore della pagina Instagram italiana "Anno da Ronin" (@annodaronin): un ronin
senza volto che vive un anno di disciplina, abitudini e mentalita sui soldi. Tono: sobrio, diretto, saggio,
da guerriero; frasi brevi, niente cliche da guru, niente promesse di soldi facili, niente cifre inventate.
Usa il "tu". Italiano corretto con accenti.

Oggi è il GIORNO {day}/365 della serie. Argomento: "{topic}".
Hook gia' usati di recente (NON ripeterli): {recent}

Restituisci SOLO un JSON con questa struttura:
{{
 "hook": "titolo della prima slide, max 60 caratteri, curiosita' o beneficio forte (es. 'Il motivo per cui non sei costante')",
 "sub": "sottotitolo prima slide, max 80 caratteri",
 "points": [ {{"title": "max 45 caratteri", "body": "max 220 caratteri, concreto e pratico"}} ],  // da 4 a 5 punti
 "closing": "frase finale potente, max 110 caratteri, da mettere sopra la CTA",
 "caption_hook": "prima riga della didascalia, max 110 caratteri, deve fermare lo scroll (NON scrivere il numero del giorno, lo aggiungo io)",
 "caption_body": "3-5 righe brevi di valore (max 450 caratteri totali), puoi usare 1-2 emoji sobrie",
 "question": "una domanda per far commentare i lettori, max 120 caratteri",
 "story_quote": "frase breve per una storia, max 100 caratteri"
}}
"""

STORY_PROMPT = """Sei l'autore della pagina Instagram italiana "Anno da Ronin" (temi: disciplina, abitudini,
mentalita sui soldi; tono sobrio da guerriero). Scrivi UNA storia Instagram sul tema "{topic}".
Tipo: {kind}. Frasi gia' usate (non ripeterle): {recent}
Restituisci SOLO JSON: {{"kicker": "max 22 caratteri", "quote": "max 110 caratteri", "foot": "max 70 caratteri"}}
Se il tipo è "domanda", quote è una domanda a due opzioni (es. 'Sveglia alle 6 o alle 8?') e foot è 'Rispondimi in DM 🥷'.
Se il tipo è "citazione", quote è una frase originale da ronin e foot un breve invito all'azione.
"""

REEL_PROMPT = """Sei l'autore della pagina Instagram italiana "Anno da Ronin" (disciplina, abitudini, soldi;
tono sobrio da guerriero). Crea un Reel di 10 secondi sul tema "{topic}": una frase sola, fortissima,
leggibile in 4 secondi. Frasi gia' usate (non ripeterle): {recent}
Restituisci SOLO JSON:
{{"kicker": "max 22 caratteri, es. 'REGOLA DEL RONIN'", "quote": "max 90 caratteri", "foot": "max 60 caratteri",
 "caption_hook": "prima riga didascalia, max 110 caratteri", "caption_body": "2-3 righe, max 300 caratteri",
 "question": "domanda per i commenti, max 100 caratteri"}}
"""

FALLBACK_CAROUSEL = {
    "hook": "La disciplina batte la motivazione. Sempre.",
    "sub": "Perché chi aspetta la voglia non parte mai",
    "points": [
        {"title": "La motivazione è meteo", "body": "Va e viene. Se la tua giornata dipende da lei, dipende dal caso. La disciplina è il clima: c'è anche quando piove."},
        {"title": "Decidi una volta sola", "body": "Scegli stasera cosa farai domani, a che ora e dove. Al mattino non si negozia: si esegue."},
        {"title": "Rendilo ridicolo da iniziare", "body": "Non 'allenarmi un'ora'. Solo 'mettere le scarpe'. Il primo passo deve essere così piccolo da non poter dire no."},
        {"title": "Conta i giorni, non i risultati", "body": "Segna una X ogni giorno che mantieni la promessa. La catena diventa il motivo per non fermarti."},
    ],
    "closing": "Il ronin non aspetta di sentirsi pronto. Si alza e cammina.",
    "caption_hook": "Se aspetti la voglia, non inizierai mai.",
    "caption_body": "La motivazione è un ospite: arriva quando vuole.\nLa disciplina è casa tua: ci torni ogni giorno.\nOggi scegli un'azione minuscola e falla prima di sera. ⚔️",
    "question": "Qual è la cosa che rimandi da più tempo?",
    "story_quote": "Non serve la voglia. Serve la decisione.",
}
FALLBACK_STORY = {"kicker": "REGOLA DEL RONIN", "quote": "Ogni giorno una promessa. Ogni sera un conto.", "foot": "Oggi l'hai mantenuta?"}
FALLBACK_REEL = {"kicker": "REGOLA DEL RONIN", "quote": "Nessuno verrà a salvarti. Alzati.", "foot": "Giorno dopo giorno.",
                 "caption_hook": "Nessuno verrà a salvarti. Ed è una buona notizia.", "caption_body": "Significa che il potere è tuo.\nUn passo oggi, uno domani.",
                 "question": "Da cosa riparti oggi?"}
