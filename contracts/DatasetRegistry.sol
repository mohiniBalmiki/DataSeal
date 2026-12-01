// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title DatasetRegistry
/// @notice Stores one Merkle root per dataset version. Data stays off-chain; only the
///         root, a version label, a licence pointer, the contributor and a timestamp go on-chain.
contract DatasetRegistry {
    struct Version {
        bytes32 root;
        string label;
        string licenceURI;
        address contributor;
        uint256 timestamp;
    }

    mapping(string => Version[]) private versions;

    event VersionRegistered(string indexed datasetId, uint256 index, bytes32 root, address contributor);

    function registerVersion(
        string calldata datasetId,
        bytes32 root,
        string calldata label,
        string calldata licenceURI
    ) external returns (uint256 index) {
        require(bytes(datasetId).length > 0, "empty dataset id");
        require(root != bytes32(0), "empty root");
        versions[datasetId].push(Version(root, label, licenceURI, msg.sender, block.timestamp));
        index = versions[datasetId].length - 1;
        emit VersionRegistered(datasetId, index, root, msg.sender);
    }

    function versionCount(string calldata datasetId) external view returns (uint256) {
        return versions[datasetId].length;
    }

    function getVersion(string calldata datasetId, uint256 index)
        external
        view
        returns (bytes32 root, string memory label, string memory licenceURI, address contributor, uint256 timestamp)
    {
        require(index < versions[datasetId].length, "no such version");
        Version storage v = versions[datasetId][index];
        return (v.root, v.label, v.licenceURI, v.contributor, v.timestamp);
    }
}
