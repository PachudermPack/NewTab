const DEFAULT_CONFIG={
background:"./FirefoxCustomBack.webp",
side:[
{name:"YouTube",url:"https://www.youtube.com/",icon:"./icons/youtube.webp"},
{name:"Twitch",url:"https://www.twitch.tv/",icon:"./icons/twitch.webp"},
{name:"Reddit",url:"https://www.reddit.com/",icon:"./icons/reddit.webp"},
{name:"VK",url:"https://vk.com/im",icon:"./icons/vk.webp"},
{name:"DonationAlerts",url:"https://www.donationalerts.com/dashboard",icon:"./icons/donation.webp"},
{name:"Chess",url:"https://www.chess.com/home",icon:"./icons/chess.webp"}
],
dock:[
{name:"DeepSeek",url:"https://chat.deepseek.com/",icon:"./icons/deepseek.webp"},
{name:"Grok",url:"https://grok.com/",icon:"./icons/grok.webp"},
{name:"ChatGPT",url:"https://chatgpt.com/",icon:"./icons/gpt.webp"},
{name:"Suno",url:"https://suno.com/",icon:"./icons/suno.webp"},
{name:"GitHub",url:"https://github.com/PachudermPack",icon:"./icons/github.webp"},
{name:"VirusTotal",url:"https://www.virustotal.com/gui/home/upload",icon:"./icons/virustotal.webp"},
{name:"Drive",url:"https://drive.google.com/drive",icon:"./icons/drive.webp"},
{name:"Gmail",url:"https://mail.google.com/mail",icon:"./icons/gmail.webp"}
]
};

const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"})[c]);
const getDefaults=()=>structuredClone(DEFAULT_CONFIG);
const loadConfig=()=>({...getDefaults(),...window.USER_CONFIG});
