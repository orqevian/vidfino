import {FluentProvider} from "@fluentui/react-components";
import {StrictMode} from "react";
import {createRoot} from "react-dom/client";

import {App} from "./popup/App";
import {useThemePreference} from "./popup/useThemePreference";
import "./index.css";

// Action popups size their own viewport from their document. Percentage/vh caps
// on that document feed the initial 25px viewport back into its preferred size.
const isActionPopup = chrome.extension?.getViews?.({type: "popup"}).includes(window) ?? false;
document.documentElement.dataset.surface = isActionPopup ? "popup" : "panel";

function PopupRoot() {
  const { theme, themePreference, setThemePreference } = useThemePreference();

  return (
    <FluentProvider className="gd4b-provider" theme={theme}>
      <App
        themePreference={themePreference}
        onThemePreferenceChange={(nextPreference) => void setThemePreference(nextPreference)}
      />
    </FluentProvider>
  );
}

createRoot(document.getElementById("app") as HTMLElement).render(
  <StrictMode>
    <PopupRoot />
  </StrictMode>,
);
