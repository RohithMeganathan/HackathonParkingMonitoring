const { getDefaultConfig, mergeConfig } = require('@react-native/metro-config');

const defaultConfig = getDefaultConfig(__dirname);

// Gradle/CMake create and delete short-lived directories under android/.cxx and
// android/build while building. Without Watchman, Metro's Node watcher follows
// them and crashes with ENOENT, so they must never be watched.
const nativeBuildArtifacts = /[\\/]node_modules[\\/].*[\\/]android[\\/](\.cxx|\.gradle|build)[\\/].*/;

/**
 * Metro configuration
 * https://reactnative.dev/docs/metro
 */
const config = {
  resolver: {
    blockList: [
      ...(Array.isArray(defaultConfig.resolver.blockList)
        ? defaultConfig.resolver.blockList
        : [defaultConfig.resolver.blockList].filter(Boolean)),
      nativeBuildArtifacts,
      /[\\/]android[\\/](\.cxx|\.gradle|build)[\\/].*/,
    ],
  },
};

module.exports = mergeConfig(defaultConfig, config);
