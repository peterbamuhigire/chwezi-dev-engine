// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "LendingCore",
    platforms: [.macOS(.v13)],
    targets: [
        .target(name: "LendingCore", path: "Sources/Domain"),
        .testTarget(name: "LendingCoreTests", dependencies: ["LendingCore"], path: "Tests/Domain")
    ]
)
