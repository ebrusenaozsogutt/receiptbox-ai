# The text recogniser plugin names the Chinese, Devanagari, Japanese and Korean models. The app
# only bundles the Latin one (Turkish), so those classes are missing on purpose.
-dontwarn com.google.mlkit.vision.text.chinese.**
-dontwarn com.google.mlkit.vision.text.devanagari.**
-dontwarn com.google.mlkit.vision.text.japanese.**
-dontwarn com.google.mlkit.vision.text.korean.**

# ML Kit starts its parts by name, through their empty constructors. Its own rules keep the
# classes but not the constructors, and R8 removes those: then no text or QR code can be read,
# only in release builds (P-137).
-keep class * implements com.google.firebase.components.ComponentRegistrar {
    void <init>();
}
