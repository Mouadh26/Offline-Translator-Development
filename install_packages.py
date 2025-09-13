import argostranslate.package
import argostranslate.translate

# List of paths to your downloaded .argosmodel files
package_paths = [
    r'C:\Users\pc\Desktop\projet_stage\models\translate-fr_en-1_9.argosmodel',
    r'C:\Users\pc\Desktop\projet_stage\models\translate-ar_en-1_0.argosmodel',
    r'C:\Users\pc\Desktop\projet_stage\models\translate-en_ar-1_0.argosmodel',
]

# Install the packages
for package_path in package_paths:
    argostranslate.package.install_from_path(package_path)

# Verify installation
installed_languages = argostranslate.translate.get_installed_languages()
for lang in installed_languages:
    print(f"Installed language: {lang.code} - {lang.name}")
