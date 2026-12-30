// ONLY < fabric-1.20
package io.github.kituin.chatimage.mixin;

import net.minecraft.client.texture.AbstractTexture;
import net.minecraft.client.texture.TextureManager;
import net.minecraft.util.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import java.util.Map;

/** Before Fabric 1.20, destroyTexture leaves the texture and native pixels in this map. */
@Mixin(TextureManager.class)
public interface TextureManagerAccessor {
    @Accessor("textures")
    Map<Identifier, AbstractTexture> chatimage$getTextures();
}
