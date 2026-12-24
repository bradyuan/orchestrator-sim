// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// Draft for discussion. A service contract exposes which Orchestrator each payment rail counts
/// toward, so the SRA no longer needs self-declared (payer, operator) lists.
interface IOrchestratorAttribution {
    /// Set once, when the payer opens the rail, with the payer's own consent.
    event RailAttributed(uint256 indexed railId, address indexed payer, address indexed operator, bytes32 orchestratorId);

    /// Zero means unattributed: the rail counts toward nobody.
    function orchestratorOf(uint256 railId) external view returns (bytes32 orchestratorId);
}

interface IPermissionlessRegistry {
    event Registered(bytes32 indexed id, address indexed wallet, uint256 bond);
    event Flagged(bytes32 indexed id, uint64 indexed quarter, bytes32 evidence);
    event Slashed(bytes32 indexed id, uint64 indexed quarter, uint256 bondBurned, uint256 payoutBurned);

    function register(address wallet) external payable returns (bytes32 id);
    /// Payout counted for a quarter never exceeds bondOf(id) divided by the bond multiple.
    function bondOf(bytes32 id) external view returns (uint256);
    /// Starts the exit; the bond stays slashable until every counted quarter has cleared its audit window.
    function requestExit(bytes32 id) external;
}
