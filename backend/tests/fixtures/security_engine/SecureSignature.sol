// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureSignature {
    address public trustedSigner;
    mapping(address => uint256) public nonces;

    constructor(address _signer) {
        trustedSigner = _signer;
    }

    // NEGATIVE: Invalidate nonce and verify signer != address(0)
    function executeOrder(bytes32 messageHash, uint8 v, bytes32 r, bytes32 s) external {
        address signer = ecrecover(messageHash, v, r, s);
        require(signer != address(0), "Invalid signature");
        require(signer == trustedSigner, "Unauthorized");
        nonces[signer]++;
    }
}
