package io.github.kituin.chatimage.widget;

import io.github.kituin.ChatImageCode.ChatImageConfig;
// IF >= fabric-26.1
//import net.minecraft.client.gui.components.Tooltip;
// ELSE IF >= fabric-1.19.3
//import net.minecraft.client.gui.tooltip.Tooltip;
// END IF
import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.SimpleUtil.*;

public class TimeOutSlider extends SettingSliderWidget {

// IF >= fabric-26.1
//    public TimeOutSlider() {
//        super(100, 100, 150, 20, CONFIG.timeout, 3, 60);
//        this.updateMessage();
//        this.tip = Tooltip.create(createTranslatableComponent("timeout.chatimage.tooltip"));
//        this.setTooltip(this.tip);
//    }
// ELSE IF >= fabric-1.19.3
//    public TimeOutSlider() {
//        super(100, 100, 150, 20, CONFIG.timeout, 3, 60);
//        this.updateMessage();
//        this.tip = Tooltip.of(createTranslatableComponent("timeout.chatimage.tooltip"));
//        this.setTooltip(this.tip);
//    }
// ELSE
//    public TimeOutSlider(int x, int y, int width, int height, TooltipSupplier tooltipSupplier) {
//        super(x, y, width, height, CONFIG.timeout, 3, 60, tooltipSupplier);
//        this.updateMessage();
//    }
// END IF
    @Override
    protected void updateMessage() {
        this.setMessage(composeGenericOptionText(
                createTranslatableComponent("timeout.chatimage.gui"),
                createLiteralComponent(String.valueOf(this.position)))
                .append(" ")
                .append(createTranslatableComponent("seconds.chatimage.gui")));
        CONFIG.timeout = this.position;
        ChatImageConfig.saveConfig(CONFIG);
    }
}
