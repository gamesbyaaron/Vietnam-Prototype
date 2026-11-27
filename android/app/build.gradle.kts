// Masher-3D Android app: a full-screen WebView around dist/Masher-3D.html (the whole game in one file).
// Build: python3 tools/build_standalone.py && cd android && ./gradlew assembleRelease
import java.util.Base64

plugins { id("com.android.application") }

// CI passes the run number so every build installs over the previous one.
val buildNumber = (System.getenv("BUILD_NUMBER") ?: "1").toInt()

// Signing: a real key from the KEYSTORE_BASE64 / KEYSTORE_PASSWORD / KEY_ALIAS / KEY_PASSWORD
// secrets when set, otherwise the repo's prototype key (android/prototype.keystore, NOT secret).
val ksFile: File = System.getenv("KEYSTORE_BASE64")?.takeIf { it.isNotBlank() }?.let {
    val f = layout.buildDirectory.file("release.keystore").get().asFile
    f.parentFile.mkdirs(); f.writeBytes(Base64.getMimeDecoder().decode(it)); f
} ?: rootProject.file("prototype.keystore")
val usingSecretKey = !System.getenv("KEYSTORE_BASE64").isNullOrBlank()

android {
    namespace = "com.gamesbyaaron.masher3d"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.gamesbyaaron.masher3d"
        minSdk = 24
        targetSdk = 35
        versionCode = buildNumber
        versionName = "0.2.$buildNumber"
    }
    signingConfigs {
        create("release") {
            storeFile = ksFile
            storePassword = if (usingSecretKey) System.getenv("KEYSTORE_PASSWORD") else "masher3d"
            keyAlias = if (usingSecretKey) System.getenv("KEY_ALIAS") else "masher3d"
            keyPassword = if (usingSecretKey) System.getenv("KEY_PASSWORD") else "masher3d"
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

// Copy the single-file game into the app's assets before every build.
val copyGame by tasks.registering(Copy::class) {
    from(rootProject.file("../dist/Masher-3D.html"))
    into(layout.projectDirectory.dir("src/main/assets"))
    rename { "index.html" }
}
tasks.named("preBuild") { dependsOn(copyGame) }
