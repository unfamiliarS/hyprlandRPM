#include <qpa/qplatformthemefactory_p.h>
#include <qpa/qplatformthemeplugin.h>

// Qt 6 loads its own KDE plugin. Only Qt 5 needs the qt5ct theme here.
class RedOSQt5Theme final : public QPlatformThemePlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QPlatformThemeFactoryInterface_iid FILE "theme.json")
public:
    QPlatformTheme *create(const QString &key, const QStringList &) override {
        if (key.compare(QStringLiteral("kde"), Qt::CaseInsensitive) != 0)
            return nullptr;
        return QPlatformThemeFactory::create(QStringLiteral("qt5ct"));
    }
};

#include "theme.moc"
