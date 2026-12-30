package io.github.kituin.chatimage.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** The selected string alone cannot distinguish either side of repeated text. */
// IF >= *-26.1
//@Mixin(net.minecraft.client.gui.components.EditBox.class)
// ELSE IF >= fabric-1.16.5
//@Mixin(net.minecraft.client.gui.widget.TextFieldWidget.class)
// ELSE IF forge-1.16.5
//@Mixin(net.minecraft.client.gui.widget.TextFieldWidget.class)
// ELSE
//@Mixin(net.minecraft.client.gui.components.EditBox.class)
// END IF
public interface EditBoxAccessor {
// IF < fabric-26.1
//    @Accessor("selectionEnd")
// ELSE
//    @Accessor("highlightPos")
// END IF
    int chatimage$anchor();
}
