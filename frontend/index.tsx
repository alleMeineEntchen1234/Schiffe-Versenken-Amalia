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
	eigeneTreffer,
	gegnerTreffer,
}: {
	sendWsMessage: (data: any) => void;
	eigeneSchiffe: {
		schiff: string;
		position: string;
		richtung: "nach-links" | "nach-unten";
	}[];
	eigeneTreffer: Record<string, "getroffen" | "versenkt">;
	gegnerTreffer: Record<string, "getroffen" | "nicht_getroffen" | "versenkt">;
}) {
	function feldHatSchiff(feld: string) {
		for (const schiff of eigeneSchiffe) {
			const startX = spalten.indexOf(schiff.position[0]);
			const startY = reihen.indexOf(schiff.position[1]);

			for (let i = 0; i < schiffgroessen[schiff.schiff]; i++) {
				const pos =
					schiff.richtung === "nach-links"
						? spalten[startX + i] + reihen[startY]
						: spalten[startX] + reihen[startY + i];

				if (pos === feld) {
					return true;
				}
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

						return (
							<div
								style={{
									width: "100%",
									height: "100%",
									backgroundColor:
										pos in eigeneTreffer
											? "red"
											: feldHatSchiff(pos)
												? "blue"
												: "white",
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
						const result = gegnerTreffer[pos];

						let color = "white";
						if (result === "nicht_getroffen") color = "lightgray";
						if (result === "getroffen") color = "red";
						if (result === "versenkt") color = "darkred";

						return (
							<div
								onClick={() => {
									if (result) return; // don't shoot twice

									sendWsMessage({
										event: "schießen",
										feld: pos,
									});
								}}
								style={{
									width: "100%",
									height: "100%",
									cursor: result ? "default" : "pointer",
									backgroundColor: color,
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
	const [name, setName] = useState("");

	const [eigeneSchiffe, setEigeneSchiffe] = useState<
		{
			schiff: string;
			position: string;
			richtung: "nach-links" | "nach-unten";
		}[]
	>([]);

	const [eigeneTreffer, setEigeneTreffer] = useState<
		Record<string, "getroffen" | "versenkt">
	>({});
	const [gegnerTreffer, setGegnerTreffer] = useState<
		Record<string, "getroffen" | "nicht_getroffen" | "versenkt">
	>({});

	function onWsMessage(data: any) {
		console.log(data);

		switch (data.event) {
			case "Spiel_startet":
				setState("platzieren");
				break;

			case "gegner_schießt":
				setState("GegnerSchießt");
				break;

			case "schießen":
				setState("schießen");
				break;

			case "other_shoot_result":
				setEigeneTreffer((old) => ({
					...old,
					[data.feld]: data.result,
				}));
				setState("schießen");
				break;

			case "shoot_result":
				setGegnerTreffer((old) => ({
					...old,
					[data.feld]: data.result,
				}));
				setState("GegnerSchießt");
				break;

			case "end":
				alert(data.win ? "Gewonnen!" : "Verloren!");
				setState("login");
				break;
		}
	}

	const { connect, send } = useWebSocket(onWsMessage);

	useEffect(() => {
		if (state === "AufGegnerWarten") {
			connect(
				`${window.location.protocol.replace("http", "ws")}//${window.location.host}/ws?${new URLSearchParams(
					{
						name,
					},
				)}`,
			);
		}
	}, [state, name, connect]);

	return (
		<div>
			<style>{`
				table {
					background:black;
				}
				td{
					width:20px;
					height:20px;
					background:white;
					text-align:center;
				}
			`}</style>

			<h1>SCHIFFE VERSENKEN!</h1>

			{state === "login" && (
				<Login name={name} setName={setName} setState={setState} />
			)}

			{state === "AufGegnerWarten" && <h2>Auf Gegner warten…</h2>}

			{state === "platzieren" && (
				<Platzieren
					sendWsMessage={(msg) => {
						setEigeneSchiffe(msg.schiffe);
						send(msg);
					}}
					setState={setState}
				/>
			)}

			{state === "GegnerSchiffe" && <h2>Gegner platziert Schiffe…</h2>}

			{(state === "schießen" || state === "GegnerSchießt") && (
				<>
					<h2>
						{state === "schießen"
							? "Du bist am Zug"
							: "Gegner ist am Zug"}
					</h2>

					<Spiel
						sendWsMessage={send}
						eigeneSchiffe={eigeneSchiffe}
						eigeneTreffer={eigeneTreffer}
						gegnerTreffer={gegnerTreffer}
					/>
				</>
			)}
		</div>
	);
}
ReactDOM.createRoot(document.getElementById("app")!).render(<App />);
