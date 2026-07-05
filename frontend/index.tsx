import ReactDOM from "react-dom/client";
import React, {
	JSX,
	use,
	useCallback,
	useEffect,
	useRef,
	useState,
} from "react";
const reihen = ["1", "2", "3", "4", "5", "6", "7", "8"];
const spalten = ["A", "B", "C", "D", "E", "F", "G", "H"];
const schiffgroessen: { [key: string]: number } = {
	Zerstörer: 2,
	UBoot: 3,
	Kreuzer: 3,
	Schlachtschiff: 4,
	Flugzeugträger: 5,
};
type MyComponentCallable = (x: string, y: string) => JSX.Element;
type State =
	| "platzieren"
	| "login"
	| "AufGegnerWarten"
	| "GegnerSchiffe"
	| "GegnerSchießt"
	| "schießen";
function Feld({ feld }: { feld: MyComponentCallable }) {
	return (
		<table>
			<tbody>
				<tr>
					<td />
					{spalten.map((x) => (
						<td key={x}>{x}</td>
					))}
				</tr>
				{reihen.map((reihe) => (
					<tr key={reihe}>
						<td>{reihe}</td>
						{spalten.map((spalte) => (
							<td key={spalte}>{feld(reihe, spalte)}</td>
						))}
					</tr>
				))}
			</tbody>
		</table>
	);
}

function Schiff({
	richtung,
	schiff,
}: {
	richtung: "nach-links" | "nach-unten";
	schiff: string;
}) {
	return (
		<div
			style={{
				position: "absolute",
				width:
					24 *
						(richtung == "nach-links"
							? schiffgroessen[schiff]
							: 1) -
					4,
				height:
					24 *
						(richtung == "nach-unten"
							? schiffgroessen[schiff]
							: 1) -
					4,
				backgroundColor: "blue",
				borderRadius: "12px",
				pointerEvents: "none",
			}}
		></div>
	);
}

function Platzieren({
	sendWsMessage,
	setState,
}: {
	sendWsMessage: (data: any) => void;
	setState: (state: State) => void;
}) {
	const [ausgewählt, setAusgewählt] = useState<null | string>(null);
	const [richtung, setRichtung] = useState<"nach-links" | "nach-unten">(
		"nach-links",
	);
	const [hover, setHover] = useState<{
		reihe: string;
		spalte: string;
	} | null>(null);
	const [Schiffe, setschiffe] = useState<
		{
			schiff: string;
			position: string;
			richtung: "nach-links" | "nach-unten";
		}[]
	>([]);
	const kannPlatzieren =
		ausgewählt != null &&
		hover != null &&
		(richtung == "nach-links"
			? spalten.indexOf(hover.spalte) + schiffgroessen[ausgewählt] <=
				spalten.length
			: reihen.indexOf(hover.reihe) + schiffgroessen[ausgewählt] <=
				reihen.length);

	// TODO: check if position is free
	useEffect(() => {
		if (Schiffe.length == Object.keys(schiffgroessen).length) {
			sendWsMessage({
				event: "Schiff",
				schiffe: Schiffe,
			});
			setState("GegnerSchiffe");
		}
	}, [Schiffe]);

	return (
		<div>
			<div style={{ display: "flex", gap: "10px" }}>
				<Feld
					feld={(reihe, spalte) => (
						<div
							onMouseEnter={() => setHover({ reihe, spalte })}
							style={{
								width: "100%",
								height: "100%",
							}}
							onClick={() => {
								if (!kannPlatzieren) {
									return;
								}
								setschiffe([
									...Schiffe,
									{
										schiff: ausgewählt,
										position: spalte + reihe,
										richtung,
									},
								]);
								setAusgewählt(null);
							}}
						>
							{hover &&
							hover.reihe == reihe &&
							hover.spalte == spalte &&
							kannPlatzieren ? (
								<Schiff
									richtung={richtung}
									schiff={ausgewählt}
								/>
							) : (
								<div />
							)}
							{Schiffe.map(
								({ schiff, position, richtung }) =>
									position == spalte + reihe && (
										<Schiff
											key={schiff}
											richtung={richtung}
											schiff={schiff}
										/>
									),
							)}
						</div>
					)}
				/>
				<div>
					{Object.entries(schiffgroessen).map(
						([schiffname, laenge]) =>
							!Schiffe.some(
								({ schiff }) => schiff == schiffname,
							) && (
								<div
									key={schiffname}
									style={{ padding: "5px" }}
								>
									<button
										onClick={() => {
											setAusgewählt(schiffname);
										}}
									>
										{schiffname} ({laenge})
									</button>
								</div>
							),
					)}
					<div
						onClick={() => {
							setRichtung(
								richtung == "nach-links"
									? "nach-unten"
									: "nach-links",
							);
						}}
						style={{ fontSize: "30px" }}
					>
						🔄
					</div>
				</div>
			</div>
		</div>
	);
}

function Login({
	name,
	setName,
	setState,
}: {
	name: string;
	setName: (name: string) => void;
	setState: (state: State) => void;
}) {
	return (
		<div>
			<h2>Spiel erstellen</h2>
			<input
				onChange={(e) => setName(e.target.value)}
				value={name}
				placeholder="Name"
			/>
			<br />
			<button onClick={() => setState("AufGegnerWarten")}>
				Spiel starten
			</button>
			<h2>Spiel beitreten</h2>
			<input
				onChange={(e) => setName(e.target.value)}
				value={name}
				placeholder="Name"
			/>
			<br />
			<button onClick={() => setState("AufGegnerWarten")}>
				Spiel beitreten
			</button>
		</div>
	);
}
function useWebSocket(onMessage: (data: any) => void) {
	const socket = useRef<WebSocket | null>(null);

	const connect = useCallback(
		(url: string) => {
			// Already connected (or connecting)
			if (socket.current) return;

			const ws = new WebSocket(url);
			socket.current = ws;

			ws.onmessage = (e) => onMessage(JSON.parse(e.data));

			ws.onclose = () => {
				socket.current = null;
			};
		},
		[onMessage],
	);

	const send = useCallback((data: any) => {
		if (socket.current?.readyState === WebSocket.OPEN) {
			socket.current.send(JSON.stringify(data));
		}
	}, []);

	useEffect(() => {
		return () => socket.current?.close(); // only when App unmounts
	}, []);

	return { connect, send };
}
function Spiel({
	sendWsMessage,
	eigeneSchiffe,
	gegnerSchuesse,
}: {
	sendWsMessage: (data: any) => void;
	eigeneSchiffe: {
		schiff: string;
		position: string;
		richtung: "nach-links" | "nach-unten";
	}[];
	gegnerSchuesse: Record<string, boolean>;
}) {
	function hatSchiff(pos: string) {
		for (const s of eigeneSchiffe) {
			const länge = schiffgroessen[s.schiff];

			const startSpalte = spalten.indexOf(s.position[0]);
			const startReihe = reihen.indexOf(s.position.slice(1));

			for (let i = 0; i < länge; i++) {
				const feld =
					s.richtung === "nach-links"
						? spalten[startSpalte + i] + reihen[startReihe]
						: spalten[startSpalte] + reihen[startReihe + i];

				if (feld === pos) return true;
			}
		}

		return false;
	}

	return (
		<div style={{ display: "flex", gap: 40 }}>
			<div>
				<h3>Eigene Schiffe</h3>

				<Feld
					feld={(reihe, spalte) => {
						const pos = spalte + reihe;

						const schiff = hatSchiff(pos);
						const beschossen = pos in gegnerSchuesse;
						const getroffen = gegnerSchuesse[pos];

						let color = "white";

						if (schiff) color = "blue";
						if (beschossen && !schiff) color = "lightgray";
						if (beschossen && getroffen) color = "red";

						return (
							<div
								style={{
									width: "100%",
									height: "100%",
									backgroundColor: color,
								}}
							/>
						);
					}}
				/>
			</div>

			<div>
				<h3>Gegner</h3>

				<Feld
					feld={(reihe, spalte) => {
						const pos = spalte + reihe;

						return (
							<div
								onClick={() =>
									sendWsMessage({
										event: "schuss",
										feld: pos,
									})
								}
								style={{
									width: "100%",
									height: "100%",
									cursor: "pointer",
								}}
							/>
						);
					}}
				/>
			</div>
		</div>
	);
}
function App() {
	const [state, setState] = useState<State>("login");
	const [name, setName] = useState<string>("");
	const [shots, setShots] = useState<{ [k: string]: string }>({});
	const [enemyShots, setEnemyShots] = useState<{ [k: string]: string }>({});
	function onWsMessage(data: any) {
		console.log(data);
		if (data.event == "Spiel_startet") {
			setState("platzieren");
		}
		if (data.event == "gegner_schießt") {
			setState("GegnerSchießt");
		}
		if (data.event == "schießen") {
			setState("schießen");
		}
		if (data.event == "shoot_result") {
			setShots((s) => ({
				...s,
				[data.feld]: data.result,
			}));
		}

		if (data.event == "other_shoot_result") {
			setEnemyShots((s) => ({
				...s,
				[data.feld]: data.result,
			}));
			setState("schießen");
		}

		if (data.event == "schießen") {
			setState("schießen");
		}

		if (data.event == "gegner_schießt") {
			setState("GegnerSchießt");
		}

		if (data.event == "end") {
			alert(data.win ? "Gewonnen!" : "Verloren!");
		}
	}
	const { connect, send } = useWebSocket(onWsMessage);

	useEffect(() => {
		if (state === "AufGegnerWarten") {
			connect(
				`ws://${window.location.host}/ws?${new URLSearchParams({ name })}`,
			);
		}
	}, [state, name, connect]);
	return (
		<div>
			<style>{`
				table {
					background-color: black;
				}
				td{
					text-align:center;
					background-color: white;
					width: 20px;
					height: 20px;
				}
				`}</style>
			<div>
				<h1>SCHIFFE VERSENKEN!</h1>
				{state == "login" && (
					<Login name={name} setName={setName} setState={setState} />
				)}
				{state == "AufGegnerWarten" && <h2> Auf Gegner warten </h2>}
				{state == "GegnerSchiffe" && (
					<h2> Gegner platziert Schiffe </h2>
				)}
				{state == "GegnerSchießt" && <h2> Gegner schießt </h2>}
				{state == "platzieren" && (
					<Platzieren sendWsMessage={send} setState={setState} />
				)}
				{(state == "schießen" || state == "GegnerSchießt") && (
					<Spiel sendWsMessage={send} />
				)}
			</div>
		</div>
	);
}

ReactDOM.createRoot(document.getElementById("app")!).render(<App />);
