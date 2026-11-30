import type { IllustrationScene } from "@/lib/scenes";

export type { IllustrationScene };

interface CommunityIllustrationProps {
  scene: IllustrationScene;
  alt: string;
  className?: string;
}

export function CommunityIllustration({ scene, alt, className = "" }: CommunityIllustrationProps) {
  return (
    <svg className={`caricature-scene ${className}`} viewBox="0 0 720 460" role="img" aria-label={alt}
      xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="scene-paper" x1="0" y1="0" x2="720" y2="460" gradientUnits="userSpaceOnUse"><stop stopColor="#F4E7D6"/><stop offset="1" stopColor="#E3EEE6"/></linearGradient>
        <pattern id="scene-grain" width="34" height="34" patternUnits="userSpaceOnUse"><circle cx="5" cy="8" r="1" fill="#5B675D" opacity=".12"/><circle cx="25" cy="27" r="1.2" fill="#5B675D" opacity=".1"/></pattern>
        <filter id="scene-shadow" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
      </defs>
      <rect width="720" height="460" rx="28" fill="url(#scene-paper)"/>
      <circle cx="610" cy="74" r="55" fill="#E9C978" opacity=".65"/>
      <path d="M0 332c120-28 220-14 326 3 124 20 259 9 394-19v144H0V332Z" fill="#C9DCCF"/>
      <path d="M47 54h139v134H47z" fill="#FAF5E9"/><path d="M59 66h115v110H59z" fill="#BDD7CE"/><path d="M116 66v110M59 121h115" stroke="#FAF5E9" strokeWidth="8"/>
      <path d="M65 174c24-37 46-41 69-13 14-19 27-21 43 1v17H65v-5Z" fill="#8EAE91"/>
      <ellipse cx="356" cy="403" rx="252" ry="22" fill="#546358" opacity=".15" filter="url(#scene-shadow)"/>
      <Character side="left" delay="0s"/>
      <Character side="right" delay=".55s"/>
      <Table />
      <SceneObject scene={scene} />
      <rect width="720" height="460" rx="28" fill="url(#scene-grain)" pointerEvents="none"/>
    </svg>
  );
}

function Character({ side, delay }: { side: "left" | "right"; delay: string }) {
  const right = side === "right";
  return (
    <g transform={`translate(${right ? 564 : 156} 430) scale(${right ? -1 : 1} 1)`}>
    <g className={`scene-character ${right ? "scene-character-right" : ""}`} style={{ animationDelay: delay }}>
      <path d="M-81 0c-2-81 12-133 47-154l34-6c47 16 78 61 81 160h-162Z" fill={right ? "#E9BE68" : "#789D8E"} stroke="#36423D" strokeWidth="4" strokeLinejoin="round"/>
      <path d="M-44-128c-32 6-44 31-35 64l26 21 23-53 53 5 23 43 18-21c-4-38-23-61-58-66l-50 7Z" fill={right ? "#F0C988" : "#F5E8D5"} stroke="#36423D" strokeWidth="4" strokeLinejoin="round"/>
      <path d="M36-134c30 3 55 16 70 35 14 18 19 35 14 53-9-15-18-22-27-23-3 16-11 26-24 30l-18-50-24-45 9 0Z" fill="#3A3030" stroke="#302D2A" strokeWidth="4" strokeLinejoin="round"/>
      <path d="M-67-121c-11 7-20 20-24 40-5 23 0 43 11 56" fill="#B97856" stroke="#36423D" strokeWidth="4" strokeLinecap="round"/>
      <ellipse cx="0" cy="-222" rx="60" ry="67" fill={right ? "#8B5943" : "#B97856"} stroke="#342F2C" strokeWidth="4"/>
      <path d="M-59-235c-3-39 18-63 55-63 33 0 57 22 57 57-18-13-38-17-59-10l-29 23-23 19-1-26Z" fill="#3A3030" stroke="#302D2A" strokeWidth="4" strokeLinejoin="round"/>
      <path d="M-38-238c12-10 25-14 39-11m21 2c9-6 18-8 28-5" stroke="#302D2A" strokeWidth="5" strokeLinecap="round"/>
      <ellipse cx="-23" cy="-220" rx="13" ry="17" fill="#FFF8E8"/><ellipse cx="24" cy="-220" rx="13" ry="17" fill="#FFF8E8"/>
      <ellipse cx="-20" cy="-218" rx="7" ry="10" fill={right ? "#577C83" : "#588477"}/><ellipse cx="27" cy="-218" rx="7" ry="10" fill={right ? "#577C83" : "#588477"}/>
      <circle cx="-22" cy="-222" r="3.5" fill="#fff"/><circle cx="25" cy="-222" r="3.5" fill="#fff"/>
      <path d="M-5-196c4 3 8 3 12 0" stroke="#6D4538" strokeWidth="3" strokeLinecap="round"/>
      <path d="M-13-182c8 9 20 9 28 0" stroke="#693D38" strokeWidth="4" strokeLinecap="round"/>
      <ellipse cx="-43" cy="-193" rx="10" ry="5" fill="#D88677" opacity=".55"/><ellipse cx="43" cy="-193" rx="10" ry="5" fill="#D88677" opacity=".55"/>
      <path d="M47-124c29-13 50-9 69 8" stroke="#36423D" strokeWidth="18" strokeLinecap="round"/>
      <path d="M105-116c19 4 27 17 18 28-9 10-23 6-28-3" fill={right ? "#8B5943" : "#B97856"} stroke="#342F2C" strokeWidth="4"/>
      <path d="M-38-123c-25 1-39 18-51 43" stroke="#36423D" strokeWidth="16" strokeLinecap="round"/>
    </g></g>
  );
}

function Table() {
  return <><path d="M99 329h522l-23 30H122l-23-30Z" fill="#CD8B65" stroke="#9D654B" strokeWidth="4" strokeLinejoin="round"/><path d="M142 359v56m435-56v56" stroke="#96664D" strokeWidth="13" strokeLinecap="round"/></>;
}

function SceneObject({ scene }: { scene: IllustrationScene }) {
  switch (scene) {
    case "idea": return <Laptop />;
    case "statement": return <SpeechNotes />;
    case "heard": return <HeardCard />;
    case "checked": return <ChecksCard />;
    case "matches": return <RoleCards />;
    case "referral": return <ReferralCard />;
    case "change": return <ChangeCard />;
    case "limits": return <LimitsCard />;
    case "compare": return <CompareCard />;
    case "trace": return <TraceCard />;
    case "layers": return <LayersCard />;
    case "policy": return <PolicyCard />;
    case "evaluation": return <EvaluationCard />;
    case "models": return <ModelReviewCard />;
  }
}

function Laptop() {
  return <g className="scene-object-float"><rect x="263" y="218" width="194" height="108" rx="12" fill="#394A44" stroke="#303A36" strokeWidth="4"/><rect x="275" y="230" width="170" height="83" rx="6" fill="#FFF9EB"/><circle cx="292" cy="247" r="6" fill="#D88B68"/><path d="M308 247h93m-93 16h112m-112 16h78" stroke="#A5BDAC" strokeWidth="6" strokeLinecap="round"/><rect x="290" y="289" width="41" height="15" rx="3" fill="#DBE9DE"/><path d="M250 327h219l-20 17H270l-20-17Z" fill="#596D62" stroke="#37463F" strokeWidth="3"/><path d="M262 108h164v64c0 12-9 21-21 21H320l-23 18 6-18h-12c-12 0-21-9-21-21v-43c0-12 9-21 21-21Z" fill="#FFFDF6" stroke="#36423D" strokeWidth="4"/><path d="M291 135h87m-87 16h64" stroke="#9AB5A4" strokeWidth="7" strokeLinecap="round"/></g>;
}

function SpeechNotes() {
  return <g className="scene-object-float"><path d="M252 87h213c13 0 23 10 23 23v70c0 13-10 23-23 23h-76l-30 22 6-22h-113c-13 0-23-10-23-23v-70c0-13 10-23 23-23Z" fill="#FFFDF5" stroke="#36423D" strokeWidth="4"/><path d="M281 123h118m-118 21h86" stroke="#9CB6A6" strokeWidth="8" strokeLinecap="round"/><circle cx="430" cy="128" r="17" fill="#EBC66D"/><path d="M421 128h18m-9-9v18" stroke="#fff9e8" strokeWidth="4" strokeLinecap="round"/><rect x="309" y="234" width="105" height="77" rx="9" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><circle cx="333" cy="258" r="8" fill="#D98C69"/><path d="M351 258h42m-60 22h61m-61 14h44" stroke="#A3B9A9" strokeWidth="6" strokeLinecap="round"/></g>;
}

function HeardCard() {
  return <g className="scene-object-float"><rect x="281" y="119" width="158" height="205" rx="12" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><path d="M319 109h82v25h-82z" rx="8" fill="#789B8A" stroke="#36423D" strokeWidth="4"/><path d="m302 170 7 7 12-14" stroke="#4B8976" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"/><path d="M334 176h82" stroke="#9DB7A7" strokeWidth="7" strokeLinecap="round"/><circle cx="311" cy="211" r="12" fill="#EBC974"/><path d="M305 211h12m-6-6v12" stroke="#6D6952" strokeWidth="3" strokeLinecap="round"/><path d="M334 211h82" stroke="#9DB7A7" strokeWidth="7" strokeLinecap="round"/><circle cx="311" cy="252" r="12" fill="#F2DFCA"/><path d="M311 244v9l6 4" stroke="#946649" strokeWidth="3" strokeLinecap="round"/><path d="M334 252h82" stroke="#9DB7A7" strokeWidth="7" strokeLinecap="round"/><circle cx="358" cy="291" r="12" fill="#F4E7D3"/><path d="M352 291h12" stroke="#946649" strokeWidth="3" strokeLinecap="round"/><path d="M334 291h82" stroke="#9DB7A7" strokeWidth="7" strokeLinecap="round"/><path d="M257 157c-19 20-19 43 0 63" stroke="#C98361" strokeWidth="5" strokeLinecap="round" strokeDasharray="4 9"/><path d="m251 214 6 8 8-7" stroke="#C98361" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function ChecksCard() {
  return <g className="scene-object-float"><rect x="268" y="86" width="183" height="248" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><rect x="324" y="76" width="70" height="21" rx="8" fill="#789B8A" stroke="#36423D" strokeWidth="4"/><CheckRow y={130} icon="clock"/><CheckRow y={180} icon="laptop"/><CheckRow y={230} icon="pin"/><CheckRow y={280} icon="shield"/></g>;
}

function CheckRow({ y, icon }: { y: number; icon: "clock" | "laptop" | "pin" | "shield" }) {
  return <g><circle cx="299" cy={y} r="17" fill="#E4EFE7" stroke="#759989" strokeWidth="2"/>{icon === "clock" && <><circle cx="299" cy={y} r="10" stroke="#4D8374" strokeWidth="3"/><path d={`M299 ${y-6}v7l5 3`} stroke="#4D8374" strokeWidth="3" strokeLinecap="round"/></>}{icon === "laptop" && <><rect x="290" y={y-9} width="18" height="13" rx="2" fill="#719687"/><path d={`M287 ${y+7}h24`} stroke="#4D8374" strokeWidth="3" strokeLinecap="round"/></>}{icon === "pin" && <><path d={`M299 ${y-11}c-7 0-11 5-11 11 0 8 11 18 11 18s11-10 11-18c0-6-4-11-11-11Z`} fill="#D88D68"/><circle cx="299" cy={y} r="3" fill="#FFF5E4"/></>}{icon === "shield" && <><path d={`m299 ${y-12} 11 4v9c-1 7-5 11-11 14-6-3-10-7-11-14v-9l11-4Z`} fill="#EBC773"/><path d={`m294 ${y} 4 4 7-8`} stroke="#4D8374" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/></>}{<path d={`M328 ${y}h89`} stroke="#A9BDAE" strokeWidth="7" strokeLinecap="round"/>}<path d={`M427 ${y-6}l5 6-5 6`} stroke="#4E8977" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function RoleCards() {
  return <g className="scene-object-float"><g transform="rotate(-8 297 223)"><RoleCard x={249} icon="laptop"/></g><g><RoleCard x={318} icon="people" selected/></g><g transform="rotate(8 423 223)"><RoleCard x={387} icon="form"/></g></g>;
}

function RoleCard({ x, icon, selected = false }: { x: number; icon: "laptop" | "people" | "form"; selected?: boolean }) {
  return <g><rect x={x} y="178" width="72" height="135" rx="10" fill={selected ? "#FFF5D8" : "#FFF9EB"} stroke={selected ? "#C98A5F" : "#36423D"} strokeWidth={selected ? 5 : 3}/><rect x={x+11} y="193" width="50" height="55" rx="8" fill="#E4EFE7"/>{icon === "laptop" && <><rect x={x+22} y="205" width="29" height="24" rx="3" fill="#526B60"/><rect x={x+25} y="208" width="23" height="17" rx="2" fill="#FFF7E8"/><path d={`M${x+19} 231h35`} stroke="#526B60" strokeWidth="3"/></>}{icon === "people" && <><circle cx={x+31} cy="211" r="8" fill="#D99570"/><circle cx={x+46} cy="211" r="8" fill="#82523D"/><path d={`M${x+19} 237c2-15 23-16 25 0m-4 0c2-15 23-16 25 0`} fill="#729888" stroke="#36423D" strokeWidth="2"/></>}{icon === "form" && <><rect x={x+23} y="201" width="27" height="37" rx="3" fill="#FFF8EA" stroke="#79998A" strokeWidth="2"/><path d={`M${x+28} 211h17m-17 8h17m-17 8h13`} stroke="#A3B8A7" strokeWidth="3" strokeLinecap="round"/></>}<path d={`M${x+14} 266h44m-44 13h34m-34 13h39`} stroke="#A9BDAE" strokeWidth="5" strokeLinecap="round"/></g>;
}

function ReferralCard() {
  return <g className="scene-object-float"><rect x="251" y="121" width="218" height="201" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><path d="M360 121v201" stroke="#D9CDB8" strokeWidth="3"/><circle cx="304" cy="157" r="20" fill="#DDEBE2"/><path d="M292 166v-12l12-9 12 9v12h-24Zm6 0v-8h12v8" stroke="#4F8474" strokeWidth="3" strokeLinejoin="round"/><circle cx="413" cy="157" r="20" fill="#F3E1C9"/><circle cx="413" cy="151" r="6" fill="#BF7957"/><path d="M402 165c2-11 20-11 22 0" fill="#D7956C"/><path d="M279 202h58m-58 20h45m-45 32h58m-58 20h45" stroke="#9EB7A6" strokeWidth="6" strokeLinecap="round"/><path d="m283 201 4 4 7-8m-11 57 4 4 7-8" stroke="#4D8976" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/><path d="M390 202h58m-58 20h45m-45 32h58m-58 20h45" stroke="#9EB7A6" strokeWidth="6" strokeLinecap="round"/><path d="m394 201 4 4 7-8m-11 57 4 4 7-8" stroke="#4D8976" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function ChangeCard() {
  return <g className="scene-object-float"><rect x="251" y="135" width="112" height="83" rx="10" fill="#394A44" stroke="#303A36" strokeWidth="4"/><rect x="261" y="145" width="92" height="61" rx="5" fill="#FFF8E9"/><circle cx="307" cy="174" r="18" fill="#CDE0D6"/><path d="M293 192c3-13 25-13 28 0" fill="#709889"/><path d="m270 151 73 50" stroke="#CC6655" strokeWidth="8" strokeLinecap="round"/><path d="M250 223h114l-12 11h-90l-12-11Z" fill="#526B60" stroke="#36423D" strokeWidth="3"/><path d="M427 125c-19 0-32 14-32 32 0 25 32 57 32 57s32-32 32-57c0-18-13-32-32-32Z" fill="#78A28F" stroke="#36423D" strokeWidth="4"/><circle cx="427" cy="157" r="10" fill="#FFF7E8"/><path d="m385 195-17 20" stroke="#6D9B87" strokeWidth="5" strokeLinecap="round" strokeDasharray="4 8"/><path d="M386 254h77" stroke="#A2B9A8" strokeWidth="7" strokeLinecap="round"/><path d="m400 245 8 9-8 9" stroke="#C98965" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function LimitsCard() {
  return <g className="scene-object-float"><g transform="rotate(-7 309 224)"><rect x="250" y="129" width="107" height="171" rx="9" fill="#E6D7C2"/><rect x="260" y="119" width="107" height="171" rx="9" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><rect x="274" y="135" width="79" height="58" rx="7" fill="#E0ECE4"/><rect x="286" y="148" width="53" height="35" rx="4" fill="#F7F0E4"/><path d="M291 176v-15h11v15m8 0v-23h12v23" stroke="#5F8C79" strokeWidth="3" strokeLinecap="round"/><path d="M275 211h75m-75 17h57m-57 17h67" stroke="#A6B9A8" strokeWidth="6" strokeLinecap="round"/></g><rect x="385" y="145" width="83" height="139" rx="9" fill="#FFF8E9" stroke="#36423D" strokeWidth="4"/><path d="M403 194c1-21 29-22 32-3 2 12-13 14-15 25m1 13v2" stroke="#BC7756" strokeWidth="6" strokeLinecap="round"/><path d="M403 258h47m-47 12h34" stroke="#A7BBA9" strokeWidth="5" strokeLinecap="round"/><circle cx="416" cy="118" r="23" fill="#EAC878" stroke="#8E674C" strokeWidth="3"/><path d="M406 118h20m-10-10v20" stroke="#FFF8E8" strokeWidth="4" strokeLinecap="round"/></g>;
}

function CompareCard() {
  return <g className="scene-object-float"><rect x="245" y="119" width="229" height="201" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><path d="M360 119v201" stroke="#D9CDB8" strokeWidth="3"/><circle cx="302" cy="157" r="22" fill="#F1E2CC"/><circle cx="302" cy="157" r="11" stroke="#9A674B" strokeWidth="4"/><path d="m311 166 10 10" stroke="#9A674B" strokeWidth="5" strokeLinecap="round"/><circle cx="416" cy="157" r="22" fill="#DFEAE1"/><path d="M405 157h22m-11-11v22" stroke="#4D8976" strokeWidth="4" strokeLinecap="round"/><path d="M274 204h66m-66 18h49m-49 33h66m-66 18h49" stroke="#A6BBAA" strokeWidth="6" strokeLinecap="round"/><path d="M385 204h66m-66 18h49m-49 33h66m-66 18h49" stroke="#A6BBAA" strokeWidth="6" strokeLinecap="round"/><path d="M350 224h20m-7-7 7 7-7 7" stroke="#CC8964" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/><path d="m411 247 5 5 10-12" stroke="#4D8976" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function ModelReviewCard() {
  return <g className="scene-object-float">
    <rect x="239" y="112" width="242" height="196" rx="14" fill="#FFF9EB" stroke="#36423D" strokeWidth="4" />
    <rect x="253" y="128" width="96" height="76" rx="9" fill="#F1E2CC" stroke="#9A674B" strokeWidth="3" />
    <circle cx="270" cy="147" r="5" fill="#9A674B" /><circle cx="288" cy="147" r="5" fill="#9A674B" /><circle cx="306" cy="147" r="5" fill="#9A674B" />
    <path d="M270 147v20h18m18-20v20h-18m-18 0v18m18-18v18m18-18v18" fill="none" stroke="#9A674B" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
    <rect x="371" y="128" width="96" height="76" rx="9" fill="#DFEAE1" stroke="#4D8976" strokeWidth="3" />
    <path d="M385 145h66m-66 13h51m-51 13h58" stroke="#79A18C" strokeWidth="6" strokeLinecap="round" />
    <path d="M301 207v14h59m59-14v14h-59" fill="none" stroke="#B8815E" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    <rect x="303" y="225" width="114" height="63" rx="10" fill="#E0ECE4" stroke="#4F8474" strokeWidth="3" />
    <path d="m322 253 8 8 15-18m13 10h40m-40 13h28" fill="none" stroke="#4F8474" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
  </g>;
}

function TraceCard() {
  return <g className="scene-object-float"><path d="M360 108v192" stroke="#A9BCA9" strokeWidth="6" strokeLinecap="round" strokeDasharray="4 11"/><g><rect x="281" y="91" width="158" height="51" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="3"/><circle cx="307" cy="116" r="13" fill="#EBD180"/><path d="M329 110h89m-89 12h65" stroke="#A6BBAA" strokeWidth="5" strokeLinecap="round"/></g><g><rect x="281" y="156" width="158" height="51" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="3"/><circle cx="307" cy="181" r="13" fill="#DBEAE0"/><path d="m300 181 5 5 9-11" stroke="#4F8977" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/><path d="M329 175h89m-89 12h65" stroke="#A6BBAA" strokeWidth="5" strokeLinecap="round"/></g><g><rect x="281" y="221" width="158" height="51" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="3"/><circle cx="307" cy="246" r="13" fill="#F0DDC7"/><path d="M302 246h10m-5-5v10" stroke="#B77955" strokeWidth="3" strokeLinecap="round"/><path d="M329 240h89m-89 12h65" stroke="#A6BBAA" strokeWidth="5" strokeLinecap="round"/></g><path d="m351 292 9 11 9-11" stroke="#CC8964" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function LayersCard() {
  return <g className="scene-object-float"><g transform="rotate(-7 325 214)"><rect x="260" y="114" width="167" height="197" rx="11" fill="#F5E4D0" stroke="#9D795D" strokeWidth="3"/><path d="M285 148c0-8 7-14 15-14h84c8 0 15 6 15 14v46c0 8-7 14-15 14h-38l-19 14 4-14h-31c-8 0-15-6-15-14v-46Z" fill="#FFF9EB" stroke="#36423D" strokeWidth="3"/><path d="M308 160h67m-67 14h50" stroke="#9AB5A4" strokeWidth="6" strokeLinecap="round"/><rect x="278" y="224" width="126" height="59" rx="8" fill="#DFECE3" stroke="#587F70" strokeWidth="3"/><circle cx="299" cy="247" r="8" fill="#EBC66D"/><path d="M316 246h71m-71 14h53" stroke="#9AB5A4" strokeWidth="5" strokeLinecap="round"/></g><g transform="rotate(7 406 221)"><rect x="372" y="139" width="87" height="173" rx="9" fill="#FFF9EB" stroke="#36423D" strokeWidth="3"/><rect x="387" y="157" width="57" height="48" rx="5" fill="#E3EEE6"/><path d="M396 194v-24h13v24m7 0v-17h13v17" stroke="#5D8C79" strokeWidth="3" strokeLinecap="round"/><path d="M387 224h57m-57 14h43m-43 14h51" stroke="#A5B9A7" strokeWidth="5" strokeLinecap="round"/></g><path d="M358 104c13-17 31-20 48-6m-1 0-12-1m12 1-2-11" stroke="#CC8964" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/></g>;
}

function PolicyCard() {
  return <g className="scene-object-float"><rect x="254" y="123" width="212" height="194" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><path d="M360 123v194" stroke="#D9CDB8" strokeWidth="3"/><circle cx="307" cy="159" r="22" fill="#F5E4C8"/><path d="M297 153h20m-20 8h20m-20 8h14" stroke="#896548" strokeWidth="3" strokeLinecap="round"/><circle cx="413" cy="159" r="22" fill="#DFEBE2"/><path d="M413 146v25m-12-20 24 15m0-15-24 15" stroke="#568977" strokeWidth="3" strokeLinecap="round"/><circle cx="307" cy="208" r="14" fill="#E8C56F"/><path d="M307 199v10l7 4" stroke="#735A40" strokeWidth="3" strokeLinecap="round"/><path d="M334 208h54" stroke="#A7BBA9" strokeWidth="6" strokeLinecap="round"/><circle cx="413" cy="208" r="14" fill="#78A28F"/><path d="m406 208 5 5 9-11" stroke="#FFF8E8" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/><path d="M334 250h54m-54 17h40m15-17h54m-54 17h40" stroke="#A7BBA9" strokeWidth="6" strokeLinecap="round"/><path d="M307 289h108" stroke="#C98965" strokeWidth="4" strokeLinecap="round"/></g>;
}

function EvaluationCard() {
  return <g className="scene-object-float"><rect x="269" y="100" width="181" height="233" rx="13" fill="#FFF9EB" stroke="#36423D" strokeWidth="4"/><rect x="321" y="89" width="76" height="22" rx="8" fill="#799B8B" stroke="#36423D" strokeWidth="3"/><path d="M293 145h132" stroke="#9FB6A6" strokeWidth="6" strokeLinecap="round"/><rect x="291" y="166" width="137" height="51" rx="8" fill="#F5E9D7"/><circle cx="314" cy="191" r="13" fill="#E5C875"/><path d="M309 191h10m-5-5v10" stroke="#fff8e8" strokeWidth="2.5" strokeLinecap="round"/><path d="M339 184h73m-73 14h49" stroke="#A6BBAA" strokeWidth="5" strokeLinecap="round"/><rect x="291" y="231" width="137" height="51" rx="8" fill="#E2EEE5"/><circle cx="314" cy="256" r="13" fill="#70A18D"/><path d="m308 256 4 4 8-9" stroke="#FFF8E8" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/><path d="M339 249h73m-73 14h49" stroke="#A6BBAA" strokeWidth="5" strokeLinecap="round"/><path d="m321 301 18 17 37-39" stroke="#CC8964" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/></g>;
}
