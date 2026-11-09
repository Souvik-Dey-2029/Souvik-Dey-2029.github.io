// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableSignature {
    address public trustedSigner;

    // POSITIVE: Signature replay (missing nonce or executed hash tracking)
    // POSITIVE: Missing ecrecover zero-address check
    function executeOrder(bytes32 messageHash, uint8 v, bytes32 r, bytes32 s) external {
        address signer = ecrecover(messageHash, v, r, s);
        require(signer == trustedSigner, "Invalid signature");
    }
}
