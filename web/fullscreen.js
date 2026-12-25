// Browsers only allow fullscreen in response to a tap. iPhones do not offer it to web pages at all.
document.addEventListener("pointerup", async (event) => {
    const page = document.documentElement;
    if (event.pointerType !== "touch" || !page.requestFullscreen || document.fullscreenElement
            || matchMedia("(display-mode: fullscreen)").matches)
        return;
    try {
        await page.requestFullscreen({navigationUI: "hide"});
        await screen.orientation.lock("landscape");
    } catch (error) {
        console.warn("fullscreen:", error.message);
    }
}, true);
