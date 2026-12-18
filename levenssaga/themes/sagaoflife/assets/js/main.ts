import ArticleToc from "./article-toc"
import Data from "./data"
import FontSelector from "./font-selector"
import LanguagePicker from "./language-selector"
import MobileMenu from "./mobile-menu"
import Navigation from "./navigation"
import ProgressSaver from "./progress-saver"
import Bookshelf from "./bookshelf"
import Bundles from "./bundles"
import ReadingProgress from "./reading-progress"
import ReadingSettings from "./reading-settings"
import Search from "./search"
import SelectionLookup from "./selection-lookup"
import Shortcuts from "./shortcuts"
import ThemeSelector from "./theme-selector"

window.addEventListener("load", () => {
    Data.initialize();
    ProgressSaver.initialize();
    Bookshelf.initialize();
    Bundles.initialize();

    const fontSelector = new FontSelector();
    const languagePicker = new LanguagePicker();
    const themeSelector = new ThemeSelector();
    const navButtons = new Navigation();
    const mobileMenu = new MobileMenu();
    const readingSettings = new ReadingSettings();
    new ReadingProgress();
    new ArticleToc();
    SelectionLookup.initialize();
    new Shortcuts(readingSettings);
    Search.initialize();
})
