import ReactDOM from "react-dom/client";
import React, { useState, useEffect, useRef, useId, useMemo } from "react";

function App() {
	return (
		<div>
			<h1>Hello, world!</h1>
		</div>
	);
}

ReactDOM.createRoot(document.getElementById("app")!).render(<App />);
