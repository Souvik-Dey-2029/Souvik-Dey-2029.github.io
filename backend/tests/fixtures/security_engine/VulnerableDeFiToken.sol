// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

interface IUniswapV2Router {
    function swapExactTokensForTokens(
        uint amountIn,
        uint amountOutMin,
        address[] calldata path,
        address to,
        uint deadline
    ) external returns (uint[] memory amounts);
}

contract VulnerableDeFiToken {
    mapping(address => uint256) public userBalances;
    IUniswapV2Router public router;

    // POSITIVE: Slippage set to 0
    function executeSwap(address tokenIn, address tokenOut, uint256 amountIn) external {
        address[] memory path = new address[](2);
        path[0] = tokenIn;
        path[1] = tokenOut;
        router.swapExactTokensForTokens(amountIn, 0, path, msg.sender, block.timestamp);
    }

    // POSITIVE: Fee-on-transfer accounting mismatch
    function depositTokens(IERC20 token, uint256 amount) external {
        token.transferFrom(msg.sender, address(this), amount);
        userBalances[msg.sender] += amount;
    }

    // POSITIVE: Unchecked ERC20 transfer return value
    function withdrawTokens(IERC20 token, uint256 amount) external {
        userBalances[msg.sender] -= amount;
        token.transfer(msg.sender, amount);
    }
}
