// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VulnerableAccessControl {
    address public owner;
    bool public isInitialized;

    // POSITIVE: Unprotected initialization function
    function initialize(address _owner) external {
        owner = _owner;
    }

    // POSITIVE: Unprotected sensitive ownership change
    function setOwner(address newOwner) external {
        owner = newOwner;
    }

    // POSITIVE: Unsafe tx.origin authorization
    function withdrawAll() external {
        require(tx.origin == owner, "Not owner");
        (bool s, ) = owner.call{value: address(this).balance}("");
        require(s);
    }
}
