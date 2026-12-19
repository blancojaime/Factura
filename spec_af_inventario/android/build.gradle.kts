allprojects {
    repositories {
        google()
        mavenCentral()
    }
}

val newBuildDir: Directory =
    rootProject.layout.buildDirectory
        .dir("../../build")
        .get()
rootProject.layout.buildDirectory.value(newBuildDir)

subprojects {
    val newSubprojectBuildDir: Directory = newBuildDir.dir(project.name)
    project.layout.buildDirectory.value(newSubprojectBuildDir)
}
// Algunas librerias (p. ej. file_picker) vienen compiladas con un compileSdk antiguo
// y AGP lo rechaza. Se alinea con el compileSdk de la app.
subprojects {
    afterEvaluate {
        val lib = extensions.findByType(com.android.build.api.dsl.LibraryExtension::class.java)
        if (lib != null) {
            val app = rootProject.project(":app").extensions
                .findByType(com.android.build.api.dsl.ApplicationExtension::class.java)
            lib.compileSdk = app?.compileSdk ?: 36
        }
    }
}
subprojects {
    project.evaluationDependsOn(":app")
}

tasks.register<Delete>("clean") {
    delete(rootProject.layout.buildDirectory)
}
