// ONLY < neoforge-26.1
package io.github.kituin.chatimage;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;
// IF >= neoforge-1.21.9
//import #ResourceLocation#;
// END IF
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import org.lwjgl.glfw.GLFW;

public class KeyBindings {
    public static KeyMapping gatherManaKeyMapping;

    public static void init(RegisterKeyMappingsEvent event) {
// IF >= neoforge-1.21.9
//        var category = new KeyMapping.Category(#ResourceLocationfromNamespaceAndPath#(ChatImage.MOD_ID, "config"));
//        event.registerCategory(category);
// END IF
        gatherManaKeyMapping = new KeyMapping(
                "config.chatimage.key",
                InputConstants.Type.KEYSYM,
                GLFW.GLFW_KEY_END,
// IF >= neoforge-1.21.9
//                category);
// ELSE
//                "config.chatimage.category");
// END IF
        event.register(gatherManaKeyMapping);
    }

}
