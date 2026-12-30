// ONLY >= fabric-26.1 || >= neoforge-26.1
package io.github.kituin.chatimage.gui;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

/** Version-specific rendering signature shared by both settings pages. */
abstract class SettingsScreen extends Screen {
    SettingsScreen(Component title) {
        super(title);
    }

    @Override
// IF >= *-26.4
//    public void extractRenderState(GuiGraphicsExtractor graphics) {
//        super.extractRenderState(graphics);
// ELSE
//    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float delta) {
//        super.extractRenderState(graphics, mouseX, mouseY, delta);
// END IF
        graphics.centeredText(font, title, width / 2, height / 4 - 16, 0xffffcccc);
    }
}
