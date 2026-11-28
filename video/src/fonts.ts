// Load the display and body fonts. They're baked into the rendered video,
// so the website itself still loads no web fonts.
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

loadMono("normal", { weights: ["400", "500", "700", "800"], subsets: ["latin"] });
loadInter("normal", { weights: ["400", "500", "600"], subsets: ["latin"] });
