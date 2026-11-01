# A headless Minecraft client ("camera"): Fabric 26.1.2 with the minecraft-mcp mod, on a virtual display with
# software OpenGL. It joins the lobby so Claude can take screenshots and look around, from Docker only.
# The game files are downloaded from Mojang at first start into the camera-data volume.
FROM local/minecraft-mcp AS mods

FROM eclipse-temurin:25-jdk
RUN apt-get update \
 && apt-get install -y --no-install-recommends xvfb xauth libgl1 libgl1-mesa-dri libglx-mesa0 libegl1 \
      libxrandr2 libxcursor1 libxi6 libxxf86vm1 libxtst6 libopenal1 python3 python3-pip ca-certificates \
 && pip3 install --no-cache-dir --break-system-packages portablemc==4.4.1 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=mods /dist/client/ /opt/mods/
# Docker on Apple silicon runs ARM64 Linux, but Mojang ships LWJGL's native code for x86-64 only.
# Fetch LWJGL 3.4.1's official ARM64 Linux natives (SHA-1 checked against Maven Central) and extract the .so files.
ARG LWJGL=3.4.1
RUN set -e; mkdir -p /opt/natives /tmp/n; cd /tmp/n; \
    for m in lwjgl lwjgl-glfw lwjgl-opengl lwjgl-openal lwjgl-stb lwjgl-jemalloc lwjgl-freetype lwjgl-tinyfd; do \
      base="https://repo1.maven.org/maven2/org/lwjgl/$m/$LWJGL/$m-$LWJGL-natives-linux-arm64.jar"; \
      python3 -c "import urllib.request,sys; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" "$base" "$m.jar"; \
      python3 -c "import urllib.request,sys; print(urllib.request.urlopen(sys.argv[1]).read().decode().split()[0] + '  ' + sys.argv[2])" "$base.sha1" "$m.jar" | sha1sum -c - >/dev/null; \
      python3 -c "import zipfile,sys,os; z=zipfile.ZipFile(sys.argv[1]); [open('/opt/natives/'+os.path.basename(n),'wb').write(z.read(n)) for n in z.namelist() if n.endswith('.so')]" "$m.jar"; \
    done; rm -rf /tmp/n; ls /opt/natives
COPY --chmod=755 camera.sh /usr/local/bin/camera
ENV LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe MESA_GL_VERSION_OVERRIDE=4.5
WORKDIR /mc
ENTRYPOINT ["camera"]
