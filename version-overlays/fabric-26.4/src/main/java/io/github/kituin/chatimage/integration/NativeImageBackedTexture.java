package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.ExternalTextureProvider;
import net.minecraft.client.renderer.texture.TextureResources;
import net.minecraft.resources.Identifier;
import org.jetbrains.annotations.Nullable;

import java.io.IOException;
import java.nio.file.Path;

public class NativeImageBackedTexture implements AutoCloseable {
    @Nullable
    private NativeImage image;
    @Nullable
    private TextureResources resources;

    public NativeImageBackedTexture(NativeImage image) {
        this.image = image;
        this.initializeTexture();
    }

    private void initializeTexture() {
        NativeImage currentImage = this.image;
        if (currentImage == null) {
            throw new IllegalStateException("Cannot initialize a disposed texture");
        }
        this.resources = TextureResources.from2dImage(() -> "chatimage_dynamic", currentImage);
    }

    public static void register(Identifier id, NativeImageBackedTexture texture) {
        if (texture.resources == null) {
            throw new IllegalStateException("Cannot register a disposed texture");
        }
        Minecraft.getInstance().getTextureManager().registerProvider(id, new ExternalTextureProvider(texture.resources));
    }

    @Nullable
    public NativeImage getImage() {
        return this.image;
    }

    public void setImage(NativeImage image) {
        if (this.image != null) {
            this.image.close();
        }
        this.image = image;
    }

    @Override
    public void close() {
        if (this.resources != null) {
            this.resources.close();
            this.resources = null;
        }
        if (this.image != null) {
            this.image.close();
            this.image = null;
        }
    }

    public void dumpContents(Identifier id, Path path) throws IOException {
        if (this.image != null) {
            String string = id.toDebugFileName() + ".png";
            Path path2 = path.resolve(string);
            this.image.writeToFile(path2);
        }
    }
}
